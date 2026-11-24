#!/usr/bin/env bash
set -euo pipefail

NAME="${1:-}"
COPILOT="${2:-}"
FORCE="${3:-}"

for arg in "$@"; do
  if [[ "$arg" == "--force" || "$arg" == "-f" ]]; then
    FORCE="--force"
  fi
done

if [[ -z "$NAME" ]]; then
  echo "Usage: new.sh <name> [--copilot]"
  exit 1
fi

if [[ ! "$NAME" =~ ^[a-z][a-z0-9_]*$ ]]; then
  echo "Name must be snake_case and start with a letter."
  exit 1
fi

ROOT="utilities/bash/$NAME"
SCRIPT_PATH="$ROOT/$NAME.sh"

if [[ -d "$ROOT" ]]; then
  if [[ "$FORCE" == "--force" ]]; then
    rm -rf "$ROOT"
  else
    echo "Utility '$NAME' already exists at $ROOT"
    exit 1
  fi
fi

mkdir -p "$ROOT"
cat > "$SCRIPT_PATH" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail

echo "Utility running"
EOF

chmod +x "$SCRIPT_PATH"

cat > "$ROOT/README.md" <<EOF
# $NAME

## Usage

./utilities/bash/$NAME/$NAME.sh

## Notes

Describe what this utility does.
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
created_by: new
source_path:
installed: false
EOF

echo "Created Bash utility scaffold: $ROOT"
