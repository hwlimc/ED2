#!/bin/sh
set -eu
direction=${1:-}
case "$direction" in push|pull) ;; *) echo "Usage: $0 {push|pull} [--dry-run]" >&2; exit 2 ;; esac
shift
case $# in
    0) ;;
    1) [ "$1" = "--dry-run" ] || exit 2 ;;
    *) exit 2 ;;
esac
: "${ED2_REMOTE:?Set ED2_REMOTE to user@server:/path/to/ED2}"
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
mkdir -p "$root/scratch"
local_data="$root/scratch/"
remote_data="${ED2_REMOTE%/}/scratch/"
case "$direction" in
    push) exec rsync -avhP --exclude=.DS_Store "$@" -- "$local_data" "$remote_data" ;;
    pull) exec rsync -avhP --exclude=.DS_Store "$@" -- "$remote_data" "$local_data" ;;
esac
