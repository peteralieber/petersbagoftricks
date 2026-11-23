#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PYTHON_UTILS = ROOT / "utilities" / "python"


def sanitize_name(raw: str) -> str:
    candidate = re.sub(r"[^a-zA-Z0-9_]", "_", raw).lower()
    if not re.match(r"^[a-z]", candidate):
        candidate = f"tool_{candidate}"
    candidate = re.sub(r"_+", "_", candidate)
    return candidate


def write_registry(path: Path, name: str, copilot: bool, source_path: str) -> None:
    created_at = dt.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
    lines = [
        f"name: {name}",
        "type: python",
        "entry: cli",
        f"copilot: {'true' if copilot else 'false'}",
        "created_by: add",
        f"source_path: {source_path}",
        f"created_at: {created_at}",
        "installed: false",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def add_python_utility(script_path: Path, name: str, copilot: bool) -> Path:
    util_root = PYTHON_UTILS / name
    src_root = util_root / "src" / name
    if util_root.exists():
        raise FileExistsError(f"Utility '{name}' already exists at {util_root}")

    src_root.mkdir(parents=True)

    pyproject = f"""[project]
name = "{name}"
version = "0.1.0"
description = "Imported utility: {name}"
readme = "README.md"
requires-python = ">=3.10"
dependencies = []

[project.scripts]
{name} = "{name}.cli:main"

[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.build_meta"
"""

    cli = """from pathlib import Path
import runpy


def main() -> None:
    runpy.run_path(str(Path(__file__).with_name("user_script.py")), run_name="__main__")


if __name__ == "__main__":
    main()
"""

    readme = f"""# {name}

## Usage

```powershell
{name}
```

## Source

Imported from `{script_path}`.
"""

    (util_root / "pyproject.toml").write_text(pyproject, encoding="utf-8")
    (src_root / "__init__.py").write_text("", encoding="utf-8")
    (src_root / "cli.py").write_text(cli, encoding="utf-8")
    shutil.copy2(script_path, src_root / "user_script.py")
    (util_root / "README.md").write_text(readme, encoding="utf-8")
    write_registry(util_root / "utility.yaml", name, copilot, str(script_path.resolve()))
    return util_root


def main() -> None:
    parser = argparse.ArgumentParser(description="Add an existing script as a Python utility")
    parser.add_argument("path_to_script")
    parser.add_argument("name", nargs="?")
    parser.add_argument("--copilot", action="store_true")
    parser.add_argument("-p", "--prompt")
    args = parser.parse_args()

    script_path = Path(args.path_to_script)
    if not script_path.exists() or not script_path.is_file():
        raise FileNotFoundError(f"Script path not found: {script_path}")

    name = args.name if args.name else sanitize_name(script_path.stem)
    created = add_python_utility(script_path, name, args.copilot)
    print(f"Added Python utility: {created.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
