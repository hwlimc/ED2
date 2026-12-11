#!/usr/bin/env bash
#SBATCH --job-name=ed2-fla-smoke
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --output=ed2-fla-smoke-%j.out
#SBATCH --error=ed2-fla-smoke-%j.err

set -euo pipefail

# Submit from ED2/projects/fla/config with:
#   sbatch -A YOUR_HPC2N_ACCOUNT ../scripts/hpc2n_ed2_smoke.sbatch
config_dir="${SLURM_SUBMIT_DIR:-$PWD}"
if [[ ! -f "${config_dir}/ED2IN-fla.smoke" ]]; then
   echo "Submit this job from ED2/projects/fla/config." >&2
   exit 2
fi

ED2_ROOT="${ED2_ROOT:-$(cd "${config_dir}/../../.." && pwd)}"
ED2_SIF="${ED2_SIF:-${ED2_ROOT}/containers/ed2-intel.sif}"
ED2_THREADS="${SLURM_CPUS_PER_TASK:-4}"
export ED2_ROOT ED2_SIF ED2_THREADS

if [[ ! -s "${ED2_SIF}" ]]; then
   echo "Missing ED2 image: ${ED2_SIF}" >&2
   exit 2
fi

if ! command -v apptainer >/dev/null 2>&1; then
   echo "Apptainer is unavailable on this node." >&2
   exit 127
fi

# Keep any Apptainer cache in project storage, away from the small HPC2N home.
export APPTAINER_CACHEDIR="${ED2_ROOT}/.apptainer-cache"
mkdir -p "${APPTAINER_CACHEDIR}"

cd "${config_dir}"
exec "${ED2_ROOT}/projects/fla/scripts/run_ed2.sh" ED2IN-fla.smoke
