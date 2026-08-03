#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import subprocess
import sys
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[2]
PYTHON_UTILS = ROOT / "utilities" / "python"


def parse_simple_yaml(path: Path) -> Dict[str, str]:
    data: Dict[str, str] = {}
    if not path.exists():
        return data
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        data[key.strip()] = value.strip()
    return data


def write_simple_yaml(path: Path, data: Dict[str, str]) -> None:
    lines = [f"{k}: {v}" for k, v in data.items()]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def discover() -> List[Path]:
    return sorted(path for path in PYTHON_UTILS.glob("*/pyproject.toml"))


def install_utility(pyproject_path: Path) -> None:
    utility_dir = pyproject_path.parent
    print(f"Installing {utility_dir.name} in editable mode...")
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "-e", str(utility_dir)],
        check=True,
        cwd=ROOT,
    )

    registry = utility_dir / "utility.yaml"
    data = parse_simple_yaml(registry)
    if data:
        data["installed"] = "true"
        data["installed_at"] = dt.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
        write_simple_yaml(registry, data)


def main() -> None:
    parser = argparse.ArgumentParser(description="Install Python utilities")
    parser.add_argument("target", nargs="?", default="all", help="all or utility name")
    args = parser.parse_args()

    projects = discover()
    if not projects:
        print("No Python utilities found in utilities/python")
        return

    if args.target == "all":
        for pyproject in projects:
            install_utility(pyproject)
        print("Python utility installation pass complete.")
        return

    matched = [project for project in projects if project.parent.name == args.target]
    if not matched:
        raise ValueError(f"No Python utility named '{args.target}' found")

    install_utility(matched[0])
    print("Python utility installation pass complete.")


if __name__ == "__main__":
    main()
