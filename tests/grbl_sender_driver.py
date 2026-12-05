"""
Test driver for the GRBL GCode sender (Sender tab of a CNCJob object).

Boots the full GUI app, builds a CNCJob via the Tcl pipeline
(open Gerber -> isolate -> cncjob), then replaces the serial port with a
fake GRBL device and exercises stream_gcode_to_grbl():

  T1: happy path - all lines sent & acked, RX buffer never over 127 chars,
      comments stripped, progress reaches 100
  T2: controller answers 'error:20' on the 5th line - stream aborts with
      'error', machine stopped (feed hold + Ctrl-X + M5)
  T3: user abort after 10 acks - stream ends 'aborted', machine stopped
  T4: pause after 5 acks, resume later - no line is written while paused,
      stream completes
  T5: _grbl_identify() recognizes banner / status report / garbage
  T6: a GCode line longer than 80 chars is refused before sending

Run:  .venv/bin/python tests/grbl_sender_driver.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt5 import QtWidgets, QtCore

from app_Main import App
from appGUI import VisPyPatches

RESULTS = []


def report(name, ok, details=''):
    RESULTS.append((name, ok, details))
    print('%s: %s %s' % ('PASS' if ok else 'FAIL', name, details), flush=True)


class FakeGrblPort(object):
    """
    Minimal fake of a pyserial port connected to a GRBL controller.

    - every complete GCode line written is answered with 'ok\\r\\n'
      (released one answer per read() call to simulate a real device)
    - real-time bytes: '!' / '~' (ignored), 0x18 (soft reset -> boot banner),
      '?' (status report)
    - tracks how many characters sit unacknowledged in the "RX buffer"
    """

    def __init__(self, obj):
        self.obj = obj                  # CNCJobObject, to inject pause/abort
        self.is_open = True
        self.raw = b''                  # incomplete line accumulator
        self.pending = []               # list of (response_bytes, line_len)
        self.rx = bytearray()           # bytes available to read()
        self.rx_lengths = []            # line lengths of responses in self.rx

        self.unacked_chars = 0
        self.max_unacked_chars = 0
        self.gcode_lines = []           # decoded lines received
        self.reset_seen = False
        self.m5_seen = False
        self.feed_hold_seen = False

        # test hooks
        self.fail_on_line_no = None     # answer 'error:20' to the Nth gcode line (1-based)
        self.abort_after_acks = None    # set obj.grbl_abort_stream after N released acks
        self.pause_after_acks = None    # set obj.grbl_stream_paused after N released acks
        self.unpause_after_reads = None
        self.no_jog_support = False     # answer 'error:20' to $J commands (GRBL < 1.1)
        self.no_g10_support = False     # answer 'error:20' to G10 commands
        self.settings_dump = [          # answer to '$$'
            b'$0=10\r\n', b'$1=25\r\n', b'$10=1\r\n', b'$100=250.000\r\n', b'ok\r\n'
        ]
        self.gc_report = b'[GC:G0 G54 G17 G21 G90 G94 M5 M9 T0 F0 S0]\r\n'  # answer to '$G'
        self.acks_released = 0
        self.read_calls = 0
        self.writes_while_paused = 0

    # -- pyserial API used by the streamer ------------------------------------
    def write(self, data):
        if data == b'!':
            self.feed_hold_seen = True
            return len(data)
        if data == b'~':
            return len(data)
        if data == b'\x18':
            self.reset_seen = True
            self.pending.append((b"Grbl 1.1h ['$' for help]\r\n", 0))
            return len(data)

        if self.obj.grbl_stream_paused:
            self.writes_while_paused += 1

        self.raw += data
        while b'\n' in self.raw:
            line, self.raw = self.raw.split(b'\n', 1)
            text = line.decode('utf-8', errors='replace').strip()
            if text == '':
                self.pending.append((b'ok\r\n', 0))
                continue
            self.gcode_lines.append(text)
            self.unacked_chars += len(text) + 1
            self.max_unacked_chars = max(self.max_unacked_chars, self.unacked_chars)

            if text == '$G':
                self.pending.append((self.gc_report, 0))
                self.pending.append((b'ok\r\n', 0))
            elif text == '$$':
                for setting in self.settings_dump:
                    self.pending.append((setting, 0))
            elif self.no_g10_support and text.upper().startswith('G10'):
                self.pending.append((b'error:20\r\n', len(text) + 1))
            elif text.upper().startswith('M5'):
                self.m5_seen = True
                self.pending.append((b'ok\r\n', len(text) + 1))
            elif self.no_jog_support and text.upper().startswith('$J'):
                self.pending.append((b'error:20\r\n', len(text) + 1))
            elif self.fail_on_line_no is not None and \
                    len(self.gcode_lines) == self.fail_on_line_no:
                self.pending.append((b'error:20\r\n', len(text) + 1))
            else:
                self.pending.append((b'ok\r\n', len(text) + 1))
        return len(data)

    def readlines(self):
        # release everything pending, like a read-until-timeout would
        out = []
        while self.pending:
            response, line_len = self.pending.pop(0)
            self.unacked_chars -= line_len
            out.append(response)
        if self.rx:
            out.append(bytes(self.rx))
            del self.rx[:]
        return out

    def read(self, size=1):
        self.read_calls += 1
        if not self.rx and self.pending:
            response, line_len = self.pending.pop(0)
            self.rx.extend(response)
            self.rx_lengths.append(line_len)
            self.unacked_chars -= line_len
            self.acks_released += 1

            if self.abort_after_acks is not None and self.acks_released >= self.abort_after_acks:
                self.obj.grbl_abort_stream = True
                self.abort_after_acks = None
            if self.pause_after_acks is not None and self.acks_released >= self.pause_after_acks:
                self.obj.grbl_stream_paused = True
                self.pause_after_acks = None
        if self.unpause_after_reads is not None and self.read_calls >= self.unpause_after_reads:
            self.obj.grbl_stream_paused = False
            self.unpause_after_reads = None

        if not self.rx:
            return b''
        n = min(size, len(self.rx))
        out = bytes(self.rx[:n])
        del self.rx[:n]
        return out

    @property
    def in_waiting(self):
        return len(self.rx)

    def reset_input_buffer(self):
        # drop whatever was received but not read yet
        while self.rx_lengths:
            self.unacked_chars -= self.rx_lengths.pop(0)
        self.rx = bytearray()
        # NOTE: responses not yet released stay pending, like a device that
        # keeps answering; the streamer drains them via read()

    def close(self):
        self.is_open = False


def run_tests(fc):
    obj = fc.collection.get_by_name('margin_cnc')
    if obj is None:
        report('setup: cncjob object', False, 'margin_cnc not found')
        return False
    gcode = obj.source_file
    if not gcode:
        report('setup: source_file', False, 'empty source_file')
        return False

    # count the lines the same way the streamer does: comments stripped
    import re as _re
    total_lines = 0
    for ln in gcode.splitlines():
        s = _re.sub(r'\([^)]*\)', '', ln)
        s = s.split(';', 1)[0].strip()
        if s:
            total_lines += 1

    # ------------------------------------------------------------------ T1
    port = FakeGrblPort(obj)
    obj.grbl_ser_port = port
    progress = []
    obj.grbl_stream_progress.connect(progress.append)
    obj.stream_gcode_to_grbl(gcode)

    ok = (port.max_unacked_chars <= obj.grbl_rx_buffer_size and
          all('(' not in ln and ';' not in ln for ln in port.gcode_lines) and
          progress and progress[-1] == 100 and
          not obj.grbl_streaming)
    report('T1 happy path', ok,
           'lines=%d max_rx=%d last_progress=%s' %
           (len(port.gcode_lines), port.max_unacked_chars,
            progress[-1] if progress else None))
    obj.grbl_stream_progress.disconnect(progress.append)

    # ------------------------------------------------------------------ T2
    port = FakeGrblPort(obj)
    port.fail_on_line_no = 5
    obj.grbl_ser_port = port
    obj.stream_gcode_to_grbl(gcode)
    ok = (port.reset_seen and port.m5_seen and port.feed_hold_seen and
          len(port.gcode_lines) < total_lines and not obj.grbl_streaming)
    report('T2 error abort', ok,
           'sent=%d/%d reset=%s m5=%s' %
           (len(port.gcode_lines), total_lines, port.reset_seen, port.m5_seen))

    # ------------------------------------------------------------------ T3
    port = FakeGrblPort(obj)
    port.abort_after_acks = 10
    obj.grbl_ser_port = port
    finished = []
    obj.grbl_stream_finished.connect(finished.append)
    obj.stream_gcode_to_grbl(gcode)
    ok = (finished and finished[-1] == 'aborted' and port.reset_seen and
          port.m5_seen and not obj.grbl_streaming and not obj.grbl_abort_stream)
    report('T3 user abort', ok,
           'finished=%s sent=%d' % (finished[-1] if finished else None,
                                    len(port.gcode_lines)))
    obj.grbl_stream_finished.disconnect(finished.append)

    # ------------------------------------------------------------------ T4
    port = FakeGrblPort(obj)
    port.pause_after_acks = 5
    port.unpause_after_reads = 60
    obj.grbl_ser_port = port
    obj.stream_gcode_to_grbl(gcode)
    ok = (port.writes_while_paused == 0 and not obj.grbl_stream_paused and
          not obj.grbl_streaming and port.acks_released >= total_lines)
    report('T4 pause/resume', ok,
           'writes_while_paused=%d acks=%d' % (port.writes_while_paused,
                                               port.acks_released))

    # ------------------------------------------------------------------ T5
    ok = (obj._grbl_identify([b"Grbl 1.1h ['$' for help]\r\n"]) is True and
          obj._grbl_identify([b'<Idle|MPos:0.000,0.000,0.000|FS:0,0>\r\n']) is True and
          obj._grbl_identify([b'ok\r\n']) is True and
          obj._grbl_identify([b'random noise\r\n']) is False and
          obj._grbl_identify([]) is False)
    report('T5 identify', ok)

    # ------------------------------------------------------------------ T6
    port = FakeGrblPort(obj)
    obj.grbl_ser_port = port
    finished = []
    obj.grbl_stream_finished.connect(finished.append)
    obj.stream_gcode_to_grbl('G21\nG1 X1 Y1 F100\nG1 ' + 'X' * 100 + '\nM2\n')
    ok = (finished and finished[-1] == 'error' and len(port.gcode_lines) == 0)
    report('T6 too long line', ok,
           'finished=%s sent=%d' % (finished[-1] if finished else None,
                                    len(port.gcode_lines)))
    obj.grbl_stream_finished.disconnect(finished.append)

    # ------------------------------------------------------------------ T7
    # jog commands must be valid $J lines (regression: a stray tuple used to
    # produce '$J=G91 G21 X(5.0,) F1500.0' which GRBL rejects with error:2)
    import re as _re2
    port = FakeGrblPort(obj)
    obj.grbl_ser_port = port
    for direction in ('xplus', 'xminus', 'yplus', 'yminus', 'zplus', 'zminus', 'origin'):
        obj.on_grbl_jog(direction=direction)
    jog_re = _re2.compile(r'^\$J=G9[01] G2[01] ([XYZ]-?\d+(\.\d+)?( [XY]-?\d+(\.\d+)?)?) F\d+(\.\d+)?$')
    bad = [ln for ln in port.gcode_lines if not jog_re.match(ln)]
    # 6 single-axis jogs + 2 moves for 'origin'
    ok = len(port.gcode_lines) == 8 and not bad
    report('T7 jog commands', ok,
           'sent=%d bad=%s' % (len(port.gcode_lines), bad[:2]))

    # ------------------------------------------------------------------ T8
    # send_grbl_command must decode the bytes answers (regression: 'ok' in
    # <bytes> raised TypeError) and surface errors even with echo=False
    shell_msgs = []
    fc.inform_shell[str, bool].connect(lambda m, nl: shell_msgs.append(m))

    port = FakeGrblPort(obj)
    obj.grbl_ser_port = port
    res_ok = obj.send_grbl_command(command='G21')

    port = FakeGrblPort(obj)
    port.fail_on_line_no = 1
    obj.grbl_ser_port = port
    res_err = obj.send_grbl_command(command='M6', echo=False)
    fc.inform_shell[str, bool].disconnect()
    ok = (res_ok == 'ok' and res_err == '' and
          any('ERROR' in m.upper() for m in shell_msgs))
    report('T8 send_grbl_command', ok,
           'res_ok=%r res_err=%r shell=%s' % (res_ok, res_err, shell_msgs[-1:]))

    # ------------------------------------------------------------------ T9
    # old GRBL (pre 1.1) without $J support: jog falls back to a plain G0 move
    port = FakeGrblPort(obj)
    port.no_jog_support = True
    obj.grbl_ser_port = port
    obj.on_grbl_jog(direction='xplus')
    has_j = any(ln.startswith('$J=') for ln in port.gcode_lines)
    has_fallback = any(_re2.match(r'^G2[01] X-?[\d.]+ F[\d.]+$', ln) for ln in port.gcode_lines)
    ok = has_j and has_fallback and 'G91' in port.gcode_lines
    report('T9 jog fallback', ok, 'sent=%s' % port.gcode_lines)

    # ------------------------------------------------------------------ T10
    # zero axes: asks the active WCS ($G), reads $10 (exact match: '$10='
    # must not match '$100='), sets $10=0, sends G10 L20 Pn (current position
    # becomes 0 - NOT G10 L2 which would move the origin to machine zero),
    # restores $10
    port = FakeGrblPort(obj)
    obj.grbl_ser_port = port
    obj.on_grbl_zero(axis='x')
    seq = port.gcode_lines
    ok = seq == ['$G', '$$', '$10=0', 'G10 L20 P1 X0', '$10=1']
    report('T10 zero axes', ok, 'seq=%s' % seq)

    # ------------------------------------------------------------------ T11
    # zero axes must still work when the controller does not report $10
    # (regression: used to silently abort)
    port = FakeGrblPort(obj)
    port.settings_dump = [b'ok\r\n']
    obj.grbl_ser_port = port
    obj.on_grbl_zero(axis='all')
    seq = port.gcode_lines
    ok = 'G10 L20 P1 X0 Y0 Z0' in seq and '$10=0' not in seq
    report('T11 zero w/o $10', ok, 'seq=%s' % seq)

    # ------------------------------------------------------------------ T12
    # firmware without G10 L20 support: zero falls back to G92
    port = FakeGrblPort(obj)
    port.no_g10_support = True
    obj.grbl_ser_port = port
    obj.on_grbl_zero(axis='z')
    seq = port.gcode_lines
    ok = 'G10 L20 P1 Z0' in seq and 'G92 Z0' in seq
    report('T12 zero fallback', ok, 'seq=%s' % seq)

    # ------------------------------------------------------------------ T13
    # when another work coordinate system is active (G55), zero THAT one (P2)
    port = FakeGrblPort(obj)
    port.gc_report = b'[GC:G0 G55 G17 G21 G90 G94 M5 M9 T0 F0 S0]\r\n'
    obj.grbl_ser_port = port
    obj.on_grbl_zero(axis='all')
    seq = port.gcode_lines
    ok = 'G10 L20 P2 X0 Y0 Z0' in seq
    report('T13 zero active WCS', ok, 'seq=%s' % seq)

    return all(r[1] for r in RESULTS)


def main():
    VisPyPatches.apply_patches()
    app = QtWidgets.QApplication(sys.argv)
    fc = App(qapp=app)

    state = {'step': -1, 'ticks': 0}
    steps = [
        ('margin', 'open_gerber tests/gerber_files/simple1.gbr -outname margin'),
        ('margin_iso', 'isolate margin -dia 3 -outname margin_iso'),
        ('margin_cnc', 'cncjob margin_iso -dia 3 -outname margin_cnc'),
    ]

    def tick():
        state['ticks'] += 1
        if state['ticks'] > 240:
            timer.stop()
            print('GRBL SENDER TEST FAIL: timeout at step %d' % state['step'], flush=True)
            os._exit(1)

        if state['step'] >= 0 and state['step'] < len(steps):
            if fc.collection.get_by_name(steps[state['step']][0]) is None:
                return

        state['step'] += 1
        if state['step'] < len(steps):
            print('setup step %d: %s' % (state['step'], steps[state['step']][1]), flush=True)
            fc.shell.tcl.eval(steps[state['step']][1])
            return

        timer.stop()
        all_ok = run_tests(fc)
        print('GRBL SENDER TESTS %s' % ('PASSED' if all_ok else 'FAILED'), flush=True)
        os._exit(0 if all_ok else 1)

    timer = QtCore.QTimer()
    timer.timeout.connect(tick)
    timer.start(500)

    app.exec_()


if __name__ == '__main__':
    main()
