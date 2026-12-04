"""Reproduce crash when deleting a tool from the tools table of each tool."""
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

    failures = []

    def delete_in(tool, name):
        print('=== %s: run()' % name, flush=True)
        tool.run(toggle=True)
        app.processEvents()
        table = tool.ui.tools_table
        print('    rows: %d' % table.rowCount(), flush=True)
        if table.rowCount() == 0:
            print('    SKIP: empty table', flush=True)
            return
        table.selectRow(0)
        app.processEvents()
        print('    delete row 0 ...', flush=True)
        tool.on_tool_delete()
        app.processEvents()
        print('    OK, rows now: %d' % table.rowCount(), flush=True)

    state = {'step': 0}

    def step():
        try:
            if state['step'] == 0:
                fc.shell.tcl.eval('open_gerber tests/gerber_files/simple1.gbr -outname del_test')
            elif state['step'] == 1:
                # create a Geometry object too (Paint tool works on Geometry)
                fc.shell.tcl.eval('isolate del_test -outname del_test_geo')
                fc.shell.tcl.eval('plot_all')
            elif state['step'] == 2:
                delete_in(fc.ncclear_tool, 'NCC')
            elif state['step'] == 3:
                delete_in(fc.isolation_tool, 'Isolation')
            elif state['step'] == 4:
                delete_in(fc.paint_tool, 'Paint')
            elif state['step'] == 5:
                delete_in(fc.paste_tool, 'SolderPaste')
            elif state['step'] == 6:
                print('=== Geometry object tool table: delete', flush=True)
                fc.collection.set_active('del_test_geo')
                app.processEvents()
                geo = fc.collection.get_by_name('del_test_geo')
                print('    kind: %s, tools: %s' % (geo.kind, list(geo.tools)), flush=True)
                geo.ui_disconnect()
                geo.build_ui()  # make sure the object UI/table exists
                geo.ui_connect()
                table = geo.ui.geo_tools_table
                print('    rows: %d' % table.rowCount(), flush=True)
                if table.rowCount() == 0:
                    # add a tool from defaults first
                    geo.on_tool_add(False, dia=1.0)
                    app.processEvents()
                    print('    rows after add: %d' % table.rowCount(), flush=True)
                table.selectRow(0)
                app.processEvents()
                print('    delete row 0 ...', flush=True)
                geo.on_tool_delete(False)
                app.processEvents()
                print('    OK, rows now: %d' % table.rowCount(), flush=True)
            elif state['step'] == 7:
                print('=== Geometry: add tool from DB then delete it', flush=True)
                import simplejson as json
                db_path = os.path.expanduser('~/.FlatCAM/tools_db.FlatDB')
                if not os.path.exists(db_path):
                    print('    SKIP: no tools DB at %s' % db_path, flush=True)
                    state['step'] += 1
                    QtCore.QTimer.singleShot(900, step)
                    return
                with open(db_path) as f:
                    db = json.load(f)
                tool = list(db.values())[0]
                fc.collection.set_active('del_test_geo')
                fc.on_geometry_tool_add_from_db_executed(tool)
                app.processEvents()
                geo = fc.collection.get_by_name('del_test_geo')
                table = geo.ui.geo_tools_table
                print('    rows after DB add: %d' % table.rowCount(), flush=True)
                table.selectRow(table.rowCount() - 1)
                app.processEvents()
                geo.on_tool_delete(False)
                app.processEvents()
                print('    OK, rows now: %d' % table.rowCount(), flush=True)
            elif state['step'] == 8:
                print('=== Geometry: multi-select delete (all rows)', flush=True)
                geo = fc.collection.get_by_name('del_test_geo')
                geo.on_tool_add(False, dia=0.5)
                geo.on_tool_add(False, dia=0.8)
                app.processEvents()
                table = geo.ui.geo_tools_table
                print('    rows: %d' % table.rowCount(), flush=True)
                table.selectAll()
                app.processEvents()
                geo.on_tool_delete(False)
                app.processEvents()
                print('    OK, rows now: %d' % table.rowCount(), flush=True)
            elif state['step'] == 9:
                print('=== NCC-generated Geometry object: delete its tool', flush=True)
                fc.shell.tcl.eval('ncc del_test -outname ncc_geo -tooldia 1.0,0.5 -margin 0.0 -overlap 20 -all')
                fc.shell.tcl.eval('plot_all')
                app.processEvents()
            elif state['step'] == 10:
                geo = fc.collection.get_by_name('ncc_geo')
                if geo is None:
                    print('    SKIP: ncc_geo not created', flush=True)
                else:
                    fc.collection.set_active('ncc_geo')
                    app.processEvents()
                    geo.build_ui()
                    app.processEvents()
                    table = geo.ui.geo_tools_table
                    print('    kind: %s, rows: %d, tools: %s' % (geo.kind, table.rowCount(), list(geo.tools)),
                          flush=True)
                    table.selectRow(0)
                    app.processEvents()
                    geo.on_tool_delete(False)
                    app.processEvents()
                    print('    OK, rows now: %d' % table.rowCount(), flush=True)
            elif state['step'] == 11:
                print('DONE. failures: %s' % (failures or 'none'), flush=True)
                os._exit(1 if failures else 0)
            state['step'] += 1
            QtCore.QTimer.singleShot(900, step)
        except Exception:
            tb = traceback.format_exc()
            print('CRASH at step %d:\n%s' % (state['step'], tb), flush=True)
            failures.append((state['step'], tb.strip().splitlines()[-1]))
            state['step'] += 1
            QtCore.QTimer.singleShot(900, step)

    QtCore.QTimer.singleShot(1500, step)
    app.exec_()


if __name__ == '__main__':
    main()
