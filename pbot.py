#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import subprocess
import sys
from pathlib import Path
from typing import Dict, List

REPO_ROOT = Path(__file__).resolve().parent


def normalize_tool_type(raw: str) -> str:
    mapping = {
        "python": "python",
        "py": "python",
        "bash": "bash",
        "sh": "bash",
        "powershell": "ps",
        "pwsh": "ps",
        "ps": "ps",
    }
    value = mapping.get(raw.lower())
    if not value:
        raise ValueError(f"Unsupported utility type: {raw}")
    return value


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
    preferred_order = [
        "name",
        "type",
        "entry",
        "copilot",
        "source_path",
        "created_by",
        "created_at",
        "updated_at",
        "installed",
        "installed_at",
    ]
    lines: List[str] = []
    used = set()
    for key in preferred_order:
        if key in data:
            lines.append(f"{key}: {data[key]}")
            used.add(key)
    for key in sorted(k for k in data.keys() if k not in used):
        lines.append(f"{key}: {data[key]}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def find_registries() -> List[Path]:
    results: List[Path] = []
    for category in ["python", "bash", "powershell"]:
        base = REPO_ROOT / "utilities" / category
        if not base.exists():
            continue
        results.extend(base.glob("*/utility.yaml"))
    return sorted(results)


def find_registry_by_name(name: str) -> Path:
    for path in find_registries():
        data = parse_simple_yaml(path)
        if data.get("name") == name:
            return path
    raise ValueError(f"No utility named '{name}' found.")


def run(cmd: List[str]) -> None:
    subprocess.run(cmd, check=True, cwd=REPO_ROOT)


def dispatch_new(tool_type: str, name: str, copilot: bool) -> None:
    if tool_type == "python":
        cmd = [sys.executable, str(REPO_ROOT / "utilities" / "python" / "new.py"), name]
        if copilot:
            cmd.append("--copilot")
        run(cmd)
        return
    if tool_type == "bash":
        cmd = ["bash", "./utilities/bash/new.sh", name]
        if copilot:
            cmd.append("--copilot")
        run(cmd)
        return
    cmd = [
        "pwsh",
        "-NoProfile",
        "-File",
        str(REPO_ROOT / "utilities" / "powershell" / "new.ps1"),
        "-Name",
        name,
    ]
    if copilot:
        cmd.append("-Copilot")
    run(cmd)


def dispatch_add(tool_type: str, source: str, name: str | None, copilot: bool) -> None:
    if tool_type == "python":
        cmd = [
            sys.executable,
            str(REPO_ROOT / "utilities" / "python" / "add.py"),
            source,
        ]
        if name:
            cmd.append(name)
        if copilot:
            cmd.append("--copilot")
        run(cmd)
        return
    if tool_type == "bash":
        cmd = ["bash", "./utilities/bash/add.sh", source]
        if name:
            cmd.append(name)
        if copilot:
            cmd.append("--copilot")
        run(cmd)
        return
    cmd = [
        "pwsh",
        "-NoProfile",
        "-File",
        str(REPO_ROOT / "utilities" / "powershell" / "add.ps1"),
        "-Path",
        source,
    ]
    if name:
        cmd.extend(["-Name", name])
    if copilot:
        cmd.append("-Copilot")
    run(cmd)


def dispatch_install(tool_type: str, target: str, name: str | None = None) -> None:
    if tool_type == "python":
        cmd = [
            sys.executable,
            str(REPO_ROOT / "utilities" / "python" / "install.py"),
            target,
        ]
        run(cmd)
        return
    if tool_type == "bash":
        cmd = ["bash", "./utilities/bash/install.sh", target]
        if name:
            cmd.append(name)
        run(cmd)
        return
    cmd = [
        "pwsh",
        "-NoProfile",
        "-File",
        str(REPO_ROOT / "utilities" / "powershell" / "install.ps1"),
        "-Target",
        target,
    ]
    if name:
        cmd.extend(["-Name", name])
    run(cmd)


def cmd_add(args: argparse.Namespace) -> None:
    tool_type = normalize_tool_type(args.tool_type)
    dispatch_add(tool_type, args.path_to_script, args.name, args.copilot)


def cmd_new(args: argparse.Namespace) -> None:
    tool_type = normalize_tool_type(args.tool_type)
    name = args.name
    if not name:
        stamp = dt.datetime.utcnow().strftime("%Y%m%d%H%M%S")
        name = f"{tool_type}_tool_{stamp}"
    dispatch_new(tool_type, name, args.copilot)


def cmd_update(args: argparse.Namespace) -> None:
    targets: List[Path]
    if args.name:
        targets = [find_registry_by_name(args.name)]
    else:
        targets = find_registries()

    now = dt.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
    for registry in targets:
        data = parse_simple_yaml(registry)
        if not data:
            continue
        data["updated_at"] = now
        if args.copilot:
            data["copilot"] = "true"
        write_simple_yaml(registry, data)
        print(f"Updated {registry.relative_to(REPO_ROOT)}")


def cmd_install(args: argparse.Namespace) -> None:
    target = args.target
    maybe_name = args.name

    if target == "all":
        dispatch_install("python", "all")
        dispatch_install("bash", "all")
        dispatch_install("ps", "all")
        return

    if target in {"python", "bash", "ps"}:
        install_target = maybe_name if maybe_name else "all"
        dispatch_install(target, install_target)
        return

    registry = find_registry_by_name(target)
    data = parse_simple_yaml(registry)
    kind = normalize_tool_type(data.get("type", ""))
    dispatch_install(kind, target)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="pbot utility manager")
    sub = parser.add_subparsers(dest="command", required=True)

    add_p = sub.add_parser("add", help="Add a utility from an existing script")
    add_p.add_argument("tool_type", choices=["python", "bash", "ps"])
    add_p.add_argument("path_to_script")
    add_p.add_argument("name", nargs="?")
    add_p.add_argument("--copilot", action="store_true")
    add_p.set_defaults(func=cmd_add)

    update_p = sub.add_parser("update", help="Update utility registry metadata")
    update_p.add_argument("name", nargs="?")
    update_p.add_argument("--copilot", action="store_true")
    update_p.set_defaults(func=cmd_update)

    new_p = sub.add_parser("new", help="Create a new utility")
    new_p.add_argument("tool_type", choices=["python", "bash", "ps"])
    new_p.add_argument("name", nargs="?")
    new_p.add_argument("--copilot", action="store_true")
    new_p.set_defaults(func=cmd_new)

    install_p = sub.add_parser("install", help="Install utilities")
    install_p.add_argument("target", nargs="?", default="all")
    install_p.add_argument("name", nargs="?")
    install_p.set_defaults(func=cmd_install)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
