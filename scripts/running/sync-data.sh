#!/bin/sh
set -eu
usage() {
    echo "Usage: $0 {push|pull} [--dry-run] USER@HOST:/path/to/ED2" >&2
    exit 2
}

direction=${1:-}
case "$direction" in push|pull) ;; *) usage ;; esac
shift
case $# in
    1) dry_run= ;;
    2) [ "$1" = "--dry-run" ] || usage
       dry_run=--dry-run
       shift ;;
    *) usage ;;
esac
remote_ed2=$1
case "$remote_ed2" in
    *:*/ED2|*:*/ED2/) ;;
    *) echo "Destination must end in /ED2, for example USER@HOST:/home/user/ED2" >&2; exit 2 ;;
esac
host=${remote_ed2%%:*}
remote_path=${remote_ed2#*:}
root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
mkdir -p "$root/scratch"
if [ "$direction" = push ]; then
    ssh "$host" "mkdir -p '$remote_path/scratch'"
    source="$root/scratch/"
    target="$host:$remote_path/scratch/"
else
    source="$host:$remote_path/scratch/"
    target="$root/scratch/"
fi
exec rsync -avhP --exclude=.DS_Store ${dry_run:+"$dry_run"} -- "$source" "$target"
