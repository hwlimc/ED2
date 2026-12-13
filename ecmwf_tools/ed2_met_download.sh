#!/bin/sh
set -eu

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
repo_root=$(CDPATH= cd -- "$script_dir/.." && pwd -P)
pipeline="$script_dir/src/prepare_ed2_inputs.py"
venv_dir=${ED2_MET_VENV:-"$repo_root/.venv-met"}
python=${ED2_MET_PYTHON:-python3}

if [ "${1:-}" = --setup ]; then
    if [ "$#" -ne 1 ]; then
        printf '%s\n' 'Run --setup on its own.' >&2
        exit 2
    fi
    if [ -z "${ED2_MET_PYTHON:-}" ]; then
        python=
        for candidate in python3.14 python3.13 python3.12 python3.11 python3.10 python3 python; do
            if command -v "$candidate" >/dev/null 2>&1 &&
                "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 10))' >/dev/null 2>&1; then
                python=$candidate
                break
            fi
        done
    elif ! command -v "$python" >/dev/null 2>&1 ||
        ! "$python" -c 'import sys; sys.exit(sys.version_info < (3, 10))' >/dev/null 2>&1; then
        printf 'ED2_MET_PYTHON must point to Python 3.10 or later: %s\n' "$python" >&2
        exit 2
    fi
    if [ -z "$python" ]; then
        printf '%s\n' 'Python 3.10 or later was not found. Install Python or set ED2_MET_PYTHON to its path.' >&2
        exit 2
    fi
    printf 'Using %s (%s)\n' "$python" "$($python --version 2>&1)"
    if [ ! -x "$venv_dir/bin/python" ]; then
        "$python" -m venv "$venv_dir"
    fi
    "$venv_dir/bin/python" -m pip install --disable-pip-version-check cdsapi netCDF4 numpy h5py matplotlib
    printf 'Ready. Run "%s/ed2_met_download.sh" --help.\n' "$script_dir"
    exit 0
fi

if [ -x "$venv_dir/bin/python" ]; then
    exec "$venv_dir/bin/python" "$pipeline" "$@"
fi

for arg do
    case "$arg" in
        -h|--help|--dry-run)
            exec "$python" "$pipeline" "$@"
            ;;
    esac
done

printf 'Python environment not found at %s.\nRun "%s/ed2_met_download.sh" --setup first.\n' \
    "$venv_dir" "$script_dir" >&2
exit 2
