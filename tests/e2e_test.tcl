set_sys units MM
new
open_gerber tests/gerber_files/simple1.gbr -outname margin
isolate margin -dia 3 -outname margin_iso
cncjob margin_iso -tooldia 3 -outname margin_cnc
write_gcode margin_cnc tests/output_test.gcode
