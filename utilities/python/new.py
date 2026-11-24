#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PYTHON_UTILS = ROOT / "utilities" / "python"


def write_registry(path: Path, name: str, copilot: bool, created_by: str, source_path: str) -> None:
    created_at = dt.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
    lines = [
        f"name: {name}",
        "type: python",
        "entry: cli",
        f"copilot: {'true' if copilot else 'false'}",
        f"created_by: {created_by}",
        f"source_path: {source_path}",
        f"created_at: {created_at}",
        "installed: false",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def scaffold_new(name: str, copilot: bool, force: bool) -> Path:
    if not re.match(r"^[a-z][a-z0-9_]*$", name):
        raise ValueError("Name must be snake_case and start with a letter.")

    util_root = PYTHON_UTILS / name
    src_root = util_root / "src" / name
    if util_root.exists():
        if not force:
            raise FileExistsError(f"Utility '{name}' already exists at {util_root}")
        shutil.rmtree(util_root)

    src_root.mkdir(parents=True)

    pyproject = f"""[project]
name = "{name}"
version = "0.1.0"
description = "Small utility: {name}"
readme = "README.md"
requires-python = ">=3.10"
dependencies = []

[project.scripts]
{name} = "{name}.cli:main"

[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.build_meta"
"""

    cli = f"""def main() -> None:
    print(\"{name}: ready\")


if __name__ == \"__main__\":
    main()
"""

    readme = f"""# {name}

## Usage

```powershell
{name}
```

## Notes

Describe what this utility does and expected inputs/outputs.
"""

    (util_root / "pyproject.toml").write_text(pyproject, encoding="utf-8")
    (src_root / "__init__.py").write_text("", encoding="utf-8")
    (src_root / "cli.py").write_text(cli, encoding="utf-8")
    (util_root / "README.md").write_text(readme, encoding="utf-8")
    write_registry(util_root / "utility.yaml", name, copilot, "new", "")
    return util_root


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a new Python utility")
    parser.add_argument("name")
    parser.add_argument("--copilot", action="store_true")
    parser.add_argument("-p", "--prompt")
    parser.add_argument("-f", "--force", action="store_true")
    args = parser.parse_args()

    created = scaffold_new(args.name, args.copilot, args.force)
    print(f"Created Python utility scaffold: {created.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
