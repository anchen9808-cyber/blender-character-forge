# Launch with bash scripts/run.sh doctor. Bash 3.2 or newer, no executable bit needed.
set -euo pipefail
base=$(cd -P "$(dirname "$0")" && pwd)
choice="${BLENDER_BIN:-}"
params=()
while [[ "$#" -gt 0 ]]; do
    if [[ "$1" == --blender && "$#" -ge 2 ]]; then
        choice="$2"
        shift 2
    else
        params+=("$1")
        shift
    fi
done
set -- ${params[@]+"${params[@]}"}
if [[ -z "$choice" ]]; then choice=$(command -v blender || true); fi
if [[ -z "$choice" ]]; then
    apps=Applications
    for folder in "/$apps" "$HOME/$apps"; do
        for candidate in "$folder"/Blender.app "$folder"/Blender*.app "$folder"/Blender*/Blender*.app; do
            if [[ -d "$candidate" ]]; then choice="$candidate"; break 2; fi
        done
    done
fi
if [[ -z "$choice" ]]; then
    echo "Set BLENDER_BIN to your Blender application or binary first." >&2
    exit 2
fi
if [[ "$choice" == *.app/ ]]; then choice="${choice%/}"; fi
if [[ "$choice" == *.app ]]; then
    folder="$choice/Contents/MacOS"
    if [[ -x "$folder/Blender" ]]; then choice="$folder/Blender"; else choice="$folder/blender"; fi
elif [[ -d "$choice" ]]; then
    choice="$choice/blender"
elif [[ "$choice" != */* ]]; then
    choice=$(command -v "$choice" || true)
fi
if [[ ! -x "$choice" || -d "$choice" ]]; then echo "Invalid Blender executable" >&2; exit 2; fi
export BLENDER_BIN="$choice"
entry="$base/workflow.py"
if [[ "${1:-}" == check ]]; then entry="$base/portable_check.py"; shift; fi
if [[ "${1:-}" == visibility ]]; then entry="$base/compare_visibility.py"; shift; fi
parent=$(cd -P "$(dirname "$choice")" && pwd)
for directory in "$parent/../Resources" "$parent"; do
    for py in "$directory"/[45].*/python/bin/python3.* "$directory"/[45].*/python/bin/python3; do
        if [[ -f "$py" && -x "$py" && "$py" != *-config ]]; then
            exec "$py" -I -X utf8 -B "$entry" "$@"
        fi
    done
done
if [[ "$entry" == */compare_visibility.py ]]; then
    echo "Use Python 3.10+ for the visibility report on this custom install." >&2
    exit 2
fi
exec "$choice" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$entry" -- "$@"
