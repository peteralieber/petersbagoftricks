#!/usr/bin/env bash
set -euo pipefail

TARGET="${1:-all}"
NAME_FILTER="${2:-}"

install_one() {
  local util_dir="$1"
  local name
  name="$(basename "$util_dir")"
  local script_path="$util_dir/$name.sh"

  if [[ ! -f "$script_path" ]]; then
    echo "Skipping $name: missing $script_path"
    return
  fi

  chmod +x "$script_path"
  echo "Prepared bash utility: $name"
}

if [[ "$TARGET" == "all" ]]; then
  for d in utilities/bash/*; do
    [[ -d "$d" ]] || continue
    install_one "$d"
  done
  echo "Bash utility installation pass complete."
  exit 0
fi

if [[ "$TARGET" == "bash" ]]; then
  if [[ -n "$NAME_FILTER" ]]; then
    install_one "utilities/bash/$NAME_FILTER"
  else
    for d in utilities/bash/*; do
      [[ -d "$d" ]] || continue
      install_one "$d"
    done
  fi
  echo "Bash utility installation pass complete."
  exit 0
fi

install_one "utilities/bash/$TARGET"
echo "Bash utility installation pass complete."
