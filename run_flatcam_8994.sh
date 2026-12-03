#!/bin/bash
# FlatCAM 8.994 (merged upstream Beta) launcher — uses .venv-8994 (Python 3.8).
# TCL_LIBRARY/TK_LIBRARY are required because the uv python-build-standalone
# interpreter has a baked-in build-time path (/tools/deps) for Tcl scripts.
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYHOME="$("$DIR/.venv-8994/bin/python" -c 'import sys; print(sys.base_prefix)')"
export TCL_LIBRARY="$PYHOME/lib/tcl8.6"
export TK_LIBRARY="$PYHOME/lib/tk8.6"

# Qt decodes non-ASCII file/folder names with the locale codec, so a
# POSIX/C locale turns Cyrillic names into mojibake in file dialogs.
# Fall back to an available UTF-8 locale when the environment has none.
case "${LC_ALL:-${LC_CTYPE:-$LANG}}" in
    *[Uu][Tt][Ff]-8*|*[Uu][Tt][Ff]8*) ;;
    *)
        _avail="$(locale -a 2>/dev/null | tr 'A-Z' 'a-z' | tr -d '_-')"
        for _l in ru_RU.UTF-8 en_US.UTF-8 C.UTF-8; do
            _key="$(echo "$_l" | tr 'A-Z' 'a-z' | tr -d '_-')"
            if echo "$_avail" | grep -qx "$_key"; then
                export LANG="$_l"
                export LC_CTYPE="$_l"
                break
            fi
        done
        unset _avail _l _key
        ;;
esac

cd "$DIR"
exec "$DIR/.venv-8994/bin/python" "$DIR/FlatCAM.py" "$@"
