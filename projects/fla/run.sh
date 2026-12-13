#!/usr/bin/env bash
set -euo pipefail

project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo_dir="$(cd "${project_dir}/../.." && pwd)"

usage() {
  cat <<'HELP'
FLA ED2 research workflow (all commands run on the Linux development host)

Usage: ./run.sh <command> [--mode synthetic|external_example|real]

  audit          Inventory the existing 4x4 output and cohort counts
  prepare-demo   Generate observation templates and synthetic demonstration data
  validate      Validate the selected observation mode
  initialise    Build and validate the existing synthetic ED2.2 4x4 initial files
  simulate      Run a one-day synthetic 4x4 pilot into a separate output directory
  analyse       Audit the one-day pilot's HDF5 output
  demo          prepare-demo, initialise, simulate and analyse
  report        Print the current project summary and task status
  --help        Show this help

Only synthetic simulation is wired to native ED2 inputs. Real and external-example
modes require validated observation-to-ED2 conversion before simulation.
HELP
}

command="${1:---help}"
[[ $# -eq 0 ]] || shift
mode=synthetic
while [[ $# -gt 0 ]]; do
  case "$1" in
    --mode) [[ $# -ge 2 ]] || { echo "Missing --mode value" >&2; exit 2; }; mode="$2"; shift 2 ;;
    *) echo "Unknown argument: $1" >&2; usage; exit 2 ;;
  esac
done
case "$mode" in synthetic|external_example|real) ;; *) echo "Invalid mode: $mode" >&2; exit 2 ;; esac

python_obs() { python3 "${project_dir}/scripts/observations.py" "$@"; }
require_synthetic() {
  [[ "$mode" == synthetic ]] || { echo "Native ED2 inputs for mode '$mode' have not been validated; refusing to run synthetic files under this mode." >&2; exit 2; }
}
audit() {
  python3 "${project_dir}/scripts/audit_outputs.py" \
    "${repo_dir}/scratch/fla/outputs/initial-conditions-region-4x4" "${project_dir}/reports"
}
initialise() {
  require_synthetic
  local input_dir="${repo_dir}/scratch/fla/inputs/initial_conditions_1991/regional_4x4/inits"
  local count=0
  if [[ -d "$input_dir" ]]; then
    count="$(find "$input_dir" -maxdepth 1 -type f \( -name '*.sss' -o -name '*.pss' -o -name '*.css' \) | wc -l)"
  fi
  if [[ "$count" -eq 48 ]]; then
    echo "Reusing 48 existing native ED2 initialization files in $input_dir"
  elif [[ "$count" -eq 0 ]]; then
    python3 "${project_dir}/scripts/build_regional_4x4_example.py"
  else
    echo "Found only $count of 48 ED2 initialization files; review them before rebuilding." >&2
    exit 2
  fi
  python3 "${project_dir}/scripts/make_pilot_config.py"
}
simulate() {
  require_synthetic
  python_obs validate --mode synthetic
  python3 "${project_dir}/scripts/make_pilot_config.py"
  local output="${repo_dir}/scratch/fla/outputs/spec-demo-pilot"
  if [[ -e "${output}/history-S-1991-01-02-000000-g01.h5" ]]; then
    echo "Pilot output already exists: ${output}; analyse it or move it explicitly before rerunning." >&2
    exit 2
  fi
  "${project_dir}/scripts/run_ed2.sh" ED2IN-fla-spec-pilot
}
analyse() {
  python3 "${project_dir}/scripts/audit_outputs.py" \
    "${repo_dir}/scratch/fla/outputs/spec-demo-pilot" "${project_dir}/reports/spec-demo-pilot"
}

case "$command" in
  --help|-h|help) usage ;;
  audit) audit ;;
  prepare-demo) python_obs prepare-demo ;;
  validate) python_obs validate --mode "$mode" ;;
  initialise) initialise ;;
  simulate) simulate ;;
  analyse) analyse ;;
  demo) require_synthetic; python_obs prepare-demo; initialise; simulate; analyse ;;
  report) cat "${project_dir}/PROJECT_SUMMARY.md"; cat "${project_dir}/TASK_STATUS.json" ;;
  *) echo "Unknown command: $command" >&2; usage; exit 2 ;;
esac
