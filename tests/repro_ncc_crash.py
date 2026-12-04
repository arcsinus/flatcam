"""Reproduce crash after selecting the NCC tool."""
import faulthandler
import os
import sys
import traceback

faulthandler.enable()

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt5 import QtWidgets, QtCore

from app_Main import App
from appGUI import VisPyPatches


def main():
    VisPyPatches.apply_patches()
    app = QtWidgets.QApplication(sys.argv)
    fc = App(qapp=app)
    fc.defaults.report_usage = lambda *a, **k: None

    state = {'step': 0}

    def step():
        try:
            if state['step'] == 0:
                print('STEP 0: open gerber', flush=True)
                fc.shell.tcl.eval('open_gerber tests/gerber_files/simple1.gbr -outname ncc_test')
            elif state['step'] == 1:
                print('STEP 1: ncc tool run() with repaired config', flush=True)
                fc.ncclear_tool.run(toggle=True)
                assert len(fc.ncclear_tool.ncc_tools) > 0, 'no tools in NCC table'
                print('  tools in table: %s' % list(fc.ncclear_tool.ncc_tools), flush=True)
            elif state['step'] == 2:
                print('STEP 2: ncc tool run() with corrupted (None) default', flush=True)
                fc.defaults['tools_ncc_tools'] = None
                fc.ncclear_tool.run(toggle=True)
                assert len(fc.ncclear_tool.ncc_tools) > 0, 'fallback did not produce tools'
                print('  fallback value: %r' % fc.defaults['tools_ncc_tools'], flush=True)
            elif state['step'] == 3:
                print('STEP 3: defaults_read_form() None-guard', flush=True)
                fc.defaults['tools_ncc_tools'] = '2.0'
                mgr = fc.preferencesUiManager
                if True:
                    mgr.defaults_form_fields['tools_ncc_tools'].setText('')  # empty -> get_value() is None
                    mgr.defaults_read_form()
                    assert fc.defaults['tools_ncc_tools'] == '2.0', \
                        'None leaked into defaults: %r' % fc.defaults['tools_ncc_tools']
                    print('  guard OK, value kept: %r' % fc.defaults['tools_ncc_tools'], flush=True)
                app.processEvents()
                print('OK: no crash', flush=True)
                os._exit(0)
            state['step'] += 1
            QtCore.QTimer.singleShot(800, step)
        except Exception:
            print('CRASH REPRODUCED (python exception):', flush=True)
            print(traceback.format_exc(), flush=True)
            sys.stdout.flush()
            sys.stderr.flush()
            os._exit(1)

    QtCore.QTimer.singleShot(1500, step)
    app.exec_()


if __name__ == '__main__':
    main()
