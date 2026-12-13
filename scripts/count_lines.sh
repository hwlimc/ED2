#!/bin/sh
exec "$(dirname "$0")/maintenance/count_lines.sh" "$@"
