#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat >&2 <<'HELP'
Usage:
  projects/fla/sync-data.sh push|pull --scope met|inputs|obs|outputs/<run-name> [--dry-run] USER@HOST:/path/to/ED2

Transfers one FLA scratch scope. The remote path may be the ED2 root or the
remote projects/fla directory. Transfers never delete destination files.
HELP
  exit 2
}

[[ $# -ge 4 ]] || usage
direction="$1"
shift
[[ "$direction" == push || "$direction" == pull ]] || usage
[[ "$1" == --scope && $# -ge 3 ]] || usage
scope="$2"
shift 2
dry_run=""
if [[ "${1:-}" == --dry-run ]]; then
  dry_run="--dry-run"
  shift
fi
[[ $# == 1 ]] || usage
remote="$1"
[[ "$remote" == *:*/* ]] || usage
host="${remote%%:*}"
remote_path="${remote#*:}"

case "$remote_path" in
  */projects/fla) remote_project="$remote_path" ;;
  */ED2|*/ED2/) remote_project="${remote_path%/}/projects/fla" ;;
  *) echo "Remote path must end in /ED2 or /projects/fla." >&2; exit 2 ;;
esac

case "$scope" in
  met) relative_path="scratch/met" ;;
  inputs) relative_path="scratch/inputs" ;;
  obs) relative_path="scratch/obs" ;;
  outputs/*)
    run_name="${scope#outputs/}"
    [[ -n "$run_name" && "$run_name" != */* ]] || usage
    relative_path="scratch/outputs/$run_name"
    ;;
  *) usage ;;
esac

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
local_path="${project_root}/${relative_path}"
[[ -d "$local_path" ]] || { echo "Missing local scope: $local_path" >&2; exit 2; }
remote_target="${remote_project}/${relative_path}"

if [[ "$direction" == push ]]; then
  if [[ -n "$dry_run" ]]; then
    ssh "$host" "test -d '$remote_target'" || {
      echo "Dry-run destination must already exist: $remote_target" >&2
      exit 2
    }
  else
    ssh "$host" "mkdir -p '$remote_target'"
  fi
  source_path="$local_path/"
  target_path="${host}:${remote_target}/"
else
  mkdir -p "$local_path"
  source_path="${host}:${remote_target}/"
  target_path="$local_path/"
fi

if [[ -n "$dry_run" ]]; then
  exec rsync -avhP --exclude=.DS_Store --dry-run -- "$source_path" "$target_path"
fi
exec rsync -avhP --exclude=.DS_Store -- "$source_path" "$target_path"
