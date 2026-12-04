"""Verify: context-menu Delete in Geometry tool table + non-fatal slot exceptions."""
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

PRJ = os.path.join('tests', 'tmp', 'user_project.FlatPrj')


def fc_excepthook(exc_type, exc_value, exc_tb):
    if issubclass(exc_type, (SystemExit, KeyboardInterrupt)):
        sys.__excepthook__(exc_type, exc_value, exc_tb)
        return
    msg = ''.join(traceback.format_exception(exc_type, exc_value, exc_tb))
    sys.stderr.write("Unhandled exception in a Qt slot (ignored, the app stays alive):\n%s" % msg)


sys.excepthook = fc_excepthook


def main():
    if not os.path.exists(PRJ):
        print('SKIP: %s not found (local-only fixture, gitignored)' % PRJ, flush=True)
        os._exit(0)

    VisPyPatches.apply_patches()
    app = QtWidgets.QApplication(sys.argv)
    fc = App(qapp=app)
    fc.defaults.report_usage = lambda *a, **k: None

    def run():
        try:
            print('open_project ...', flush=True)
            fc.f_handlers.open_project(PRJ, plot=False)
            print('open_project returned', flush=True)

            geo = None
            for o in fc.collection.get_list():
                if o.kind == 'geometry':
                    geo = o
            assert geo, 'no geometry object'
            fc.collection.set_active(geo.options['name'])
            app.processEvents()
            geo.build_ui()
            app.processEvents()
            table = geo.ui.geo_tools_table
            print('rows before: %d' % table.rowCount(), flush=True)
            table.selectRow(0)
            app.processEvents()

            # trigger the REAL context menu action like a right-click -> Delete
            actions = table.actions()
            print('context actions: %s' % [a.text() for a in actions], flush=True)
            del_action = [a for a in actions if a.text() == 'Delete'][0]
            print('trigger context Delete ...', flush=True)
            del_action.trigger()
            app.processEvents()
            print('rows after: %d, tools: %s' % (table.rowCount(), list(geo.tools)), flush=True)
            assert table.rowCount() == 0, 'context Delete did not remove the tool'

            # now verify a rogue slot exception does NOT kill the app
            print('raising a rogue exception in a slot ...', flush=True)
            btn = QtWidgets.QPushButton()
            btn.clicked.connect(lambda: 1 / 0)
            btn.click()
            app.processEvents()
            print('app survived the rogue slot exception', flush=True)

            print('DONE: all good', flush=True)
            os._exit(0)
        except Exception:
            print('FAILED:', flush=True)
            print(traceback.format_exc(), flush=True)
            os._exit(1)

    QtCore.QTimer.singleShot(1500, run)
    app.exec_()


if __name__ == '__main__':
    main()
