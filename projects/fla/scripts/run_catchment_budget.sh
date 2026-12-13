#!/usr/bin/env bash
# Run the four-site diagnostic with a local ED2 executable built from this source.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
binary="$(realpath -e "${1:?Usage: run_catchment_budget.sh /path/to/ed2 [run-name]}")"
name="${2:-catchment-100ha-budget-1991}"
[[ "$name" =~ ^[A-Za-z0-9][A-Za-z0-9_-]*$ && -x "$binary" ]] || exit 2
out="$root/projects/fla/scratch/outputs/$name"
mkdir "$out"
python3 - "$root/projects/fla/config/ED2IN-fla-catchment-100ha-1991" "$out" <<'PY'
import re
import sys
from pathlib import Path

source, output = map(Path, sys.argv[1:])
config = source.read_text().replace("../outputs/catchment-100ha-1991/",
                                    f"../outputs/{output.name}/")
config, count = re.subn(r"(?m)^(\s*NL%IDETAILED\s*=\s*)0\b", r"\g<1>1", config)
if count != 1:
    raise ValueError("Expected one inactive IDETAILED setting")
(output / "ED2IN").write_text(config)
PY
cd "$root/projects/fla/config"
ulimit -s unlimited
OMP_NUM_THREADS=1 "$binary" -f "$out/ED2IN" > "$out/run.log" 2>&1
