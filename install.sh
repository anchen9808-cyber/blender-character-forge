#!/usr/bin/env bash
set -euo pipefail
root=$(cd -P "$(dirname "$0")" && pwd)
exec bash "$root/blender-character-forge/scripts/run.sh" install "$@"
