#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_root="$(cd "${script_dir}/.." && pwd)"
repo_root="$(cd "${project_root}/../.." && pwd)"
config_dir="${ED2_RUN_DIR:-${project_root}/config}"

ED2_ROOT="${ED2_ROOT:-${repo_root}}"
explicit_image="${ED2_SIF:-}${ED2_DOCKER_IMAGE:-}"
if [[ -z "${explicit_image}" && -z "${ED2_EXECUTABLE:-}" && -s "${ED2_ROOT}/containers/ed2-fla.sif" ]] &&
   { command -v apptainer >/dev/null || command -v singularity >/dev/null; }; then
   ED2_SIF="${ED2_ROOT}/containers/ed2-fla.sif"
   explicit_image="${ED2_SIF}"
fi
ED2_SIF="${ED2_SIF:-${ED2_ROOT}/containers/ed2-intel.sif}"
ED2_INPUT_DEFAULT="${ED2_INPUT:-ED2IN-fla-smoke}"
ED2_DOCKER_IMAGE="${ED2_DOCKER_IMAGE:-edmodel/ed2:gnu}"

if [[ ! -d "${config_dir}" ]]; then
   echo "Missing ED2 run directory: ${config_dir}" >&2
   exit 2
fi
config_dir="$(cd "${config_dir}" && pwd -P)"

default_threads="$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 1)"
ED2_THREADS="${ED2_THREADS:-${OMP_NUM_THREADS:-${default_threads}}}"

resolved_inputs=()
used_default_run=false
if [[ $# -eq 0 ]]; then
   resolved_inputs+=("${ED2_INPUT_DEFAULT}")
   used_default_run=true
else
   for arg in "$@"; do
      if [[ -f "${arg}" ]]; then
         resolved_inputs+=("$(basename "${arg}")")
         continue
      fi

      if [[ "${arg}" == *[\*\?\[]* ]]; then
         matches=( ${config_dir}/${arg} )
         if [[ ${#matches[@]} -gt 0 && "${matches[0]}" != "${config_dir}/${arg}" ]]; then
            for match in "${matches[@]}"; do
               [[ -f "${match}" ]] && resolved_inputs+=("$(basename "${match}")")
            done
            continue
         fi
      fi

      if [[ -f "${config_dir}/${arg}" ]]; then
         resolved_inputs+=("${arg}")
      else
         echo "Missing ED2 namelist in ${config_dir}: ${arg}" >&2
         exit 2
      fi
   done
fi

validate_met_driver() {
   local ed2_input="$1"
   local header header_path met_prefix

   header="$(sed -n -E "s/^[[:space:]]*NL%ED_MET_DRIVER_DB[[:space:]]*=[[:space:]]*['\"]([^'\"]+)['\"].*/\\1/p" "${config_dir}/${ed2_input}" | tail -n 1)"
   if [[ -z "${header}" ]]; then
      echo "Missing NL%ED_MET_DRIVER_DB in ${config_dir}/${ed2_input}." >&2
      return 2
   fi

   header_path="${header}"
   [[ "${header_path}" == /* ]] || header_path="${config_dir}/${header_path}"
   if [[ ! -s "${header_path}" ]]; then
      echo "Missing meteorological driver header: ${header_path}" >&2
      return 2
   fi

   # ED2's driver header stores the monthly file prefix on its third line.
   met_prefix="$(sed -n '3p' "${header_path}" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' -e 's/\r$//')"
   if [[ -z "${met_prefix}" ]]; then
      echo "No monthly file prefix found on line 3 of ${header_path}." >&2
      return 2
   fi
   [[ "${met_prefix}" == /* ]] || met_prefix="${config_dir}/${met_prefix}"
   if ! compgen -G "${met_prefix}*.h5" >/dev/null; then
      echo "No monthly meteorology files match the driver prefix: ${met_prefix}*.h5" >&2
      return 2
   fi
}

if ${used_default_run}; then
   default_message="DEFAULT RUN: 3-DAY SMOKE CHECK WITH ${ED2_INPUT_DEFAULT}"
   printf -v default_rule '%*s' "${#default_message}" ''
   default_rule="${default_rule// /#}"
   echo "${default_rule}" >&2
   echo "${default_message}" >&2
   echo "${default_rule}" >&2
fi

for ed2_input in "${resolved_inputs[@]}"; do
   if [[ ! -s "${config_dir}/${ed2_input}" ]]; then
      echo "Missing ED2 namelist: ${config_dir}/${ed2_input}" >&2
      exit 2
   fi
   validate_met_driver "${ed2_input}"
done

prepare_output_dirs() {
   local ed2_input="$1"
   local prefix output_dir

   while IFS= read -r prefix; do
      [[ -n "${prefix}" ]] || continue
      output_dir="$(dirname "${prefix}")"
      mkdir -p "${output_dir}"
   done < <(sed -n -E "s/^[[:space:]]*NL%(FFILOUT|SFILOUT)[[:space:]]*=[[:space:]]*['\"]([^'\"]+)['\"].*/\2/p" "${config_dir}/${ed2_input}")
}

# Project builds can include management handlers absent from the shared image.
local_ed2="${ED2_EXECUTABLE:-${project_root}/scratch/bin/ed2-fla}"
if [[ -x "${local_ed2}" && -z "${ED2_FORCE_CONTAINER:-}" && -z "${explicit_image}" ]]; then
   export OMP_NUM_THREADS="${ED2_THREADS}"
   cd "${config_dir}"
   ulimit -s unlimited
   for ed2_input in "${resolved_inputs[@]}"; do
      prepare_output_dirs "${ed2_input}"
      echo "Executable: ${local_ed2}  Namelist: ${ed2_input}"
      "${local_ed2}" -f "${ed2_input}"
   done
   exit 0
fi

if [[ "$(uname -s)" == Darwin ]] && command -v docker >/dev/null 2>&1; then
   container_cmd=docker
elif command -v apptainer >/dev/null 2>&1; then
   container_cmd=apptainer
elif command -v singularity >/dev/null 2>&1; then
   container_cmd=singularity
elif command -v docker >/dev/null 2>&1; then
   container_cmd=docker
else
   echo "Install Docker, Apptainer, or Singularity to run ED2." >&2
   exit 127
fi

if [[ "${container_cmd}" == docker ]]; then
   if ! docker info --format '{{.ServerVersion}}' >/dev/null; then
      echo "Start Docker and rerun this script." >&2
      exit 1
   fi
   if [[ "${ED2_DOCKER_IMAGE}" == edmodel/ed2:gnu ]] &&
      ! docker image inspect "${ED2_DOCKER_IMAGE}" >/dev/null 2>&1; then
      echo "Building ED2 Docker image: ${ED2_DOCKER_IMAGE}"
      docker build --tag "${ED2_DOCKER_IMAGE}" \
         --file "${ED2_ROOT}/containers/Dockerfile.gnu" "${ED2_ROOT}"
   fi
   docker_mounts=(--volume "${ED2_ROOT}:${ED2_ROOT}")
   if [[ "${config_dir}" != "${ED2_ROOT}" && "${config_dir}" != "${ED2_ROOT}/"* ]]; then
      config_parent="$(dirname "${config_dir}")"
      docker_mounts+=(--volume "${config_parent}:${config_parent}")
   fi
   image="${ED2_DOCKER_IMAGE}"
else
   if [[ ! -s "${ED2_SIF}" ]]; then
      echo "Missing Apptainer image: ${ED2_SIF}" >&2
      exit 2
   fi
   image="${ED2_SIF}"
fi

announce_run_list() {
   local ed2_input

   echo "Namelists to run (${#resolved_inputs[@]}):"
   for ed2_input in "${resolved_inputs[@]}"; do
      echo "  - ${ed2_input}"
   done
}

export OMP_NUM_THREADS="${ED2_THREADS}"
export APPTAINERENV_OMP_NUM_THREADS="${OMP_NUM_THREADS}"
export SINGULARITYENV_OMP_NUM_THREADS="${OMP_NUM_THREADS}"

echo "ED2 root:       ${ED2_ROOT}"
echo "Run directory:  ${config_dir}"
echo "Image:          ${image}"
echo "Container:      ${container_cmd}"
echo "OMP threads:    ${OMP_NUM_THREADS}"
announce_run_list

cd "${config_dir}"

for ed2_input in "${resolved_inputs[@]}"; do
   prepare_output_dirs "${ed2_input}"

   echo "Namelist:       ${ed2_input}"
   if [[ "${container_cmd}" == docker ]]; then
      docker run --rm --ulimit stack=-1 --env OMP_NUM_THREADS \
         "${docker_mounts[@]}" --workdir "${config_dir}" "${image}" ed2 -f "${ed2_input}"
   else
      "${container_cmd}" exec --bind "${ED2_ROOT}:${ED2_ROOT}" "${image}" \
         bash -lc 'cd "$1" && ulimit -s unlimited && exec ed2 -f "$2"' bash "${config_dir}" "${ed2_input}"
   fi
done
