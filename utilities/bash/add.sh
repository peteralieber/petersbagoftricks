#!/usr/bin/env bash
set -euo pipefail

SOURCE_PATH="${1:-}"
NAME="${2:-}"
COPILOT="${3:-}"

if [[ -z "$SOURCE_PATH" ]]; then
  echo "Usage: add.sh <path-to-script> [name] [--copilot]"
  exit 1
fi

if [[ ! -f "$SOURCE_PATH" ]]; then
  echo "Script path not found: $SOURCE_PATH"
  exit 1
fi

if [[ -z "$NAME" ]]; then
  BASE_NAME="$(basename "$SOURCE_PATH")"
  NAME="${BASE_NAME%.*}"
fi

NAME="$(echo "$NAME" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9_]/_/g; s/_+/_/g')"
if [[ ! "$NAME" =~ ^[a-z] ]]; then
  NAME="tool_$NAME"
fi

ROOT="utilities/bash/$NAME"
SCRIPT_PATH="$ROOT/$NAME.sh"

if [[ -d "$ROOT" ]]; then
  echo "Utility '$NAME' already exists at $ROOT"
  exit 1
fi

mkdir -p "$ROOT"
cp "$SOURCE_PATH" "$SCRIPT_PATH"
chmod +x "$SCRIPT_PATH"

cat > "$ROOT/README.md" <<EOF
# $NAME

## Usage

./utilities/bash/$NAME/$NAME.sh

## Source

Imported from $SOURCE_PATH.
EOF

if [[ "$COPILOT" == "--copilot" ]]; then
  COPILOT_VALUE="true"
else
  COPILOT_VALUE="false"
fi

cat > "$ROOT/utility.yaml" <<EOF
name: $NAME
type: bash
entry: $NAME.sh
copilot: $COPILOT_VALUE
created_by: add
source_path: $SOURCE_PATH
installed: false
EOF

echo "Added Bash utility: $ROOT"
