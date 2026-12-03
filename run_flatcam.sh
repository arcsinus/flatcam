#!/bin/bash
# FlatCAM 8.5 launcher — uses the project venv (Python 3.8).
# TCL_LIBRARY/TK_LIBRARY are required because the uv python-build-standalone
# interpreter has a baked-in build-time path (/tools/deps) for Tcl scripts.
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYHOME="$("$DIR/.venv/bin/python" -c 'import sys; print(sys.base_prefix)')"
export TCL_LIBRARY="$PYHOME/lib/tcl8.6"
export TK_LIBRARY="$PYHOME/lib/tk8.6"
cd "$DIR"
exec "$DIR/.venv/bin/python" "$DIR/FlatCAM.py" "$@"
