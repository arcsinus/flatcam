"""Load the real user project and delete the tool in its Geometry object."""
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


def main():
    if not os.path.exists(PRJ):
        print('SKIP: %s not found (local-only fixture, gitignored)' % PRJ, flush=True)
        os._exit(0)

    VisPyPatches.apply_patches()
    app = QtWidgets.QApplication(sys.argv)
    fc = App(qapp=app)
    fc.defaults.report_usage = lambda *a, **k: None

    state = {'step': 0, 'ticks': 0}

    def step():
        try:
            if state['step'] == 0:
                print('open_project ...', flush=True)
                faulthandler.dump_traceback_later(45, exit=True)  # show where it hangs
                # call directly on the GUI thread: the Tcl command runs in a worker
                # thread and deadlocks offscreen on GUI calls inside open_project
                fc.f_handlers.open_project(PRJ, plot=False)
                print('open_project returned', flush=True)
                state['step'] = 2
                step()  # continue synchronously: the event loop stalls after load
                return
            elif state['step'] == 1:
                names = [o.options['name'] for o in fc.collection.get_list()]
                state['ticks'] += 1
                if len(names) < 4 and state['ticks'] < 60:
                    print('  waiting for project load (%d): %s' % (state['ticks'], names), flush=True)
                    QtCore.QTimer.singleShot(2000, step)
                    return
                print('  objects: %s' % names, flush=True)
                state['step'] = 2
                QtCore.QTimer.singleShot(500, step)
                return
            elif state['step'] == 2:
                print('step2: scanning collection ...', flush=True)
                faulthandler.dump_traceback_later(45, exit=True)
                geo = None
                for o in fc.collection.get_list():
                    if o.kind == 'geometry':
                        geo = o
                if geo is None:
                    print('NO GEOMETRY OBJECT', flush=True)
                    os._exit(2)
                name = geo.options['name']
                print('geo object: %s tools=%s multigeo=%s' % (name, list(geo.tools), geo.multigeo), flush=True)
                fc.collection.set_active(name)
                app.processEvents()
                print('build_ui ...', flush=True)
                geo.build_ui()
                app.processEvents()
                table = geo.ui.geo_tools_table
                print('rows: %d' % table.rowCount(), flush=True)
                table.selectRow(0)
                app.processEvents()
                print('delete row 0 ...', flush=True)
                geo.on_tool_delete(False)
                app.processEvents()
                print('OK, rows now: %d' % table.rowCount(), flush=True)

                print('save project after delete ...', flush=True)
                faulthandler.dump_traceback_later(60, exit=True)
                fc.f_handlers.save_project(os.path.join('tests', 'tmp', 'user_project_saved.FlatPrj'))
                faulthandler.cancel_dump_traceback_later()
                app.processEvents()
                sz = os.path.getsize(os.path.join('tests', 'tmp', 'user_project_saved.FlatPrj'))
                print('save OK, size=%d' % sz, flush=True)

                print('DONE: no crash', flush=True)
                os._exit(0)
        except Exception:
            print('CRASH (python exception):', flush=True)
            print(traceback.format_exc(), flush=True)
            os._exit(1)

    QtCore.QTimer.singleShot(1500, step)
    app.exec_()


if __name__ == '__main__':
    main()
