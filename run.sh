#!/usr/bin/env bash
# Entry point for the currently implemented synthetic ED2 catchment pilot.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

usage() {
  cat <<'EOF'
Usage: ./run.sh COMMAND [--mode synthetic]
Commands: audit, prepare-demo, initialise, simulate, simulate-year, analyse, report, demo
The default simulation is a one-day input pilot; simulate-year runs all of 1991. Real-data and calibration
workflows are tracked as pending in TASK_STATUS.json.
EOF
}

if [[ $# -eq 0 || "${1:-}" == "--help" || "${1:-}" == "-h" ]]; then
  usage
  exit 0
fi
command_name="$1"
shift
mode=synthetic
if [[ $# -gt 0 ]]; then
  if [[ "$1" != "--mode" || $# -ne 2 ]]; then usage >&2; exit 2; fi
  mode="$2"
fi
if [[ "$mode" != synthetic ]]; then
  echo "Only synthetic mode is implemented and validated. See TASK_STATUS.json." >&2
  exit 2
fi

case "$command_name" in
  audit)
    python3 projects/fla/scripts/catchment_audit.py
    ;;
  analyse)
    python3 projects/fla/scripts/catchment_audit.py
    if [[ -s scratch/fla/outputs/catchment-100ha-1991/analysis-Q-1991-12-00-000000-g01.h5 ]]; then
      python3 projects/fla/scripts/analyze_catchment_year.py
      python3 projects/fla/scripts/check_annual_stocks.py
      Rscript projects/fla/scripts/plot_catchment_year.R .
    fi
    ;;
  prepare-demo)
    if [[ ! -s projects/fla/data/synthetic/catchment_100ha/observations/forest_inventory.csv ]]; then
      python3 projects/fla/scripts/prepare_catchment_demo.py
    fi
    if [[ ! -s projects/fla/data/synthetic/catchment_100ha/observations/eddy_flux.csv ]]; then
      python3 projects/fla/scripts/generate_synthetic_timeseries.py
    fi
    python3 projects/fla/scripts/validate_observation_mode.py init --mode synthetic
    python3 projects/fla/scripts/validate_catchment_data.py
    python3 projects/fla/scripts/validate_observation_mode.py validate --mode synthetic
    ;;
  initialise)
    if [[ ! -s scratch/fla/inputs/catchment_100ha/MANIFEST.txt ]]; then
      python3 scripts/inputs/build_ed2_inputs_from_staged.py build \
        projects/fla/data/synthetic/catchment_100ha/staging \
        scratch/fla/inputs/catchment_100ha --region-name demo100 --absolute-paths
    fi
    python3 projects/fla/scripts/make_catchment_config.py
    ;;
  simulate)
    if [[ -s scratch/fla/outputs/catchment-100ha-nofusion/history-S-1991-01-02-000000-g01.h5 ]]; then
      echo "Pilot already completed: scratch/fla/outputs/catchment-100ha-nofusion"
    else
      ED2_THREADS="${ED2_THREADS:-2}" projects/fla/scripts/run_ed2.sh ED2IN-fla-catchment-100ha-nofusion
    fi
    ;;
  simulate-year)
    if [[ -s scratch/fla/outputs/catchment-100ha-1991/history-S-1992-01-01-000000-g01.h5 ]]; then
      echo "Full-year run already completed: scratch/fla/outputs/catchment-100ha-1991"
    else
      ED2_THREADS="${ED2_THREADS:-2}" projects/fla/scripts/run_ed2.sh ED2IN-fla-catchment-100ha-1991
    fi
    ;;
  report)
    cat PROJECT_SUMMARY.md
    ;;
  demo)
    "$0" prepare-demo
    "$0" initialise
    "$0" simulate
    "$0" analyse
    ;;
  *) usage >&2; exit 2 ;;
esac
