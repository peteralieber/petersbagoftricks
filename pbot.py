#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import shutil
import subprocess
import sys
import sysconfig
import json
from pathlib import Path
from typing import Dict, Iterable, List

REPO_ROOT = Path(__file__).resolve().parent

MODEL_PRESETS = {
    "haiku": "claude-haiku-4.5",
    "sonnet": "claude-sonnet-5",
    "terra": "gpt-6.1-terra",
    "luna": "gpt-6-luna",
    "mai-flash": "mai-code-2-flash",
    "mai-code-flash": "mai-code-2-flash",
}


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


def sanitize_name(raw: str) -> str:
    candidate = re.sub(r"[^a-zA-Z0-9_]", "_", raw).lower()
    candidate = re.sub(r"_+", "_", candidate).strip("_")
    if not re.match(r"^[a-z]", candidate):
        candidate = f"tool_{candidate}"
    return candidate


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
        "model",
        "ollama_model",
        "decision_model",
        "source_path",
        "created_by",
        "created_at",
        "updated_at",
        "installed",
        "installed_method",
        "installed_shell",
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


def run(cmd: List[str], cwd: Path = REPO_ROOT) -> None:
    subprocess.run(cmd, check=True, cwd=cwd)


def dispatch_new(tool_type: str, name: str, copilot: bool, force: bool) -> None:
    if tool_type == "python":
        cmd = [sys.executable, str(REPO_ROOT / "utilities" / "python" / "new.py"), name]
        if copilot:
            cmd.append("--copilot")
        if force:
            cmd.append("--force")
        run(cmd)
        return
    if tool_type == "bash":
        cmd = ["bash", "./utilities/bash/new.sh", name]
        if copilot:
            cmd.append("--copilot")
        if force:
            cmd.append("--force")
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
    if force:
        cmd.append("-Force")
    run(cmd)


def dispatch_add(tool_type: str, source: str, name: str | None, copilot: bool) -> None:
    if tool_type == "python":
        cmd = [sys.executable, str(REPO_ROOT / "utilities" / "python" / "add.py"), source]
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


def utility_files(registry: Path) -> List[Path]:
    root = registry.parent
    files = [
        path
        for path in root.rglob("*")
        if path.is_file()
        and "egg-info" not in str(path)
        and path.name not in {"utility.yaml", "README.md"}
    ]
    return sorted(files)


def utility_entry(registry: Path) -> Path:
    data = parse_simple_yaml(registry)
    entry = data.get("entry")
    if entry:
        candidate = registry.parent / entry
        if candidate.exists():
            return candidate
        for category_root in (registry.parent,):
            found = list(category_root.rglob(entry))
            if found:
                return found[0]
    files = utility_files(registry)
    if files:
        return files[0]
    return registry.parent


def ask_for_prompt(action: str, utility_name: str) -> str:
    print(f"{action} utility '{utility_name}'.")
    return input("Describe what you want Copilot to do: ").strip()


def classify_scope(
    description: str,
    decision_model: str | None,
    ollama: str | None,
    offline: bool,
) -> str:
    if ollama:
        validate_ollama(ollama)
    prompt = (
        "Classify this request strictly as utility or app. "
        "A utility is a small, focused script or command for one task and can normally be "
        "implemented in one or a few files. An app has substantial UI, persistent state, "
        "authentication, multiple workflows, or a multi-component architecture. "
        "Reply with exactly: utility or app. Description: "
        + description
    )
    env, resolved_model = copilot_environment(decision_model or "haiku", ollama, offline)
    cmd = ["copilot", "-p", prompt, "--silent"]
    if resolved_model:
        cmd.extend(["--model", resolved_model])

    try:
        result = subprocess.run(
            cmd,
            check=True,
            cwd=REPO_ROOT,
            env=env,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError as exc:
        details = (exc.stderr or "").strip()
        message = "Copilot could not complete the utility scope decision."
        if details:
            message += " " + details
        raise RuntimeError(message) from exc

    answer = result.stdout.lower()
    if "utility" in answer and "app" not in answer:
        return "utility"
    if "app" in answer:
        return "app"

    first_line = answer.strip().splitlines()[0] if answer.strip() else ""
    if first_line.startswith("{"):
        try:
            parsed = json.loads(first_line)
            return str(parsed.get("classification", "")).lower()
        except json.JSONDecodeError:
            pass
    raise RuntimeError("The scope decision model did not return utility or app.")


def resolve_model(model: str | None) -> str:
    if not model:
        return "claude-haiku-4.5"
    return MODEL_PRESETS.get(model.lower(), model)


def copilot_environment(model: str | None, ollama: str | None, offline: bool) -> tuple[dict[str, str], str | None]:
    env = os.environ.copy()
    resolved_model = resolve_model(model)

    if ollama:
        ollama_host = env.get("OLLAMA_HOST", "http://127.0.0.1:11434").strip()
        if "://" not in ollama_host:
            ollama_host = "http://" + ollama_host
        env["COPILOT_PROVIDER_BASE_URL"] = ollama_host.rstrip("/") + "/v1"
        env["COPILOT_PROVIDER_TYPE"] = "openai"
        env["COPILOT_MODEL"] = ollama
        env["COPILOT_PROVIDER_MODEL_ID"] = ollama
        env["COPILOT_PROVIDER_WIRE_MODEL"] = ollama
        env["COPILOT_PROVIDER_MAX_PROMPT_TOKENS"] = env.get(
            "COPILOT_PROVIDER_MAX_PROMPT_TOKENS",
            "32768",
        )
        env["COPILOT_PROVIDER_MAX_OUTPUT_TOKENS"] = env.get(
            "COPILOT_PROVIDER_MAX_OUTPUT_TOKENS",
            "2048",
        )
        resolved_model = None

    if offline:
        env["COPILOT_OFFLINE"] = "true"

    return env, resolved_model


def validate_ollama(model: str) -> None:
    if shutil.which("ollama") is None:
        raise RuntimeError("Ollama is not available on PATH.")
    try:
        result = subprocess.run(
            ["ollama", "list"],
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError as exc:
        raise RuntimeError("Ollama is installed but could not list local models.") from exc
    names = {
        line.split()[0]
        for line in result.stdout.splitlines()[1:]
        if line.strip()
    }
    if model not in names:
        available = ", ".join(sorted(names)) or "none"
        raise RuntimeError(
            f"Ollama model '{model}' is not downloaded. Available models: {available}. "
            f"Install it with: ollama pull {model}"
        )


def launch_copilot(
    registry: Path,
    prompt: str | None,
    action: str,
    model: str | None = None,
    ollama: str | None = None,
    offline: bool = False,
    reasoning_effort: str | None = None,
) -> None:
    if shutil.which("copilot") is None:
        raise RuntimeError(
            "Copilot CLI is not available on PATH. Install/authenticate it, or use "
            "-e npp or -e vscode for manual editing."
        )
    if ollama:
        validate_ollama(ollama)

    data = parse_simple_yaml(registry)
    name = data.get("name", registry.parent.name)
    initial = prompt or ask_for_prompt(action, name)
    full_prompt = (
        f"{action} the singular utility '{name}' in {registry.parent}. "
        f"{initial}"
    )
    if action == "Update":
        full_prompt += " Ask the user what they want to change before making changes."
    full_prompt += (
        " Complete the operation and return control to the shell when the work is finished."
    )

    env, resolved_model = copilot_environment(model, ollama, offline)
    utility_dir = registry.parent.resolve()
    read_project = str(REPO_ROOT.resolve())
    write_utility = str(utility_dir) + os.sep + "**"

    cmd = [
        "copilot",
        "-i",
        full_prompt,
        "--mode",
        "autopilot",
        "--add-dir",
        str(REPO_ROOT),
        "--allow-tool=write(" + write_utility + ")",
        "--allow-tool=read(" + read_project + os.sep + "**)",
        "--allow-all-tools",
        "--allow-all-urls",
    ]
    if resolved_model:
        cmd.extend(["--model", resolved_model])
    if reasoning_effort:
        cmd.extend(["--reasoning-effort", reasoning_effort])

    data["model"] = ollama or resolved_model or "ollama"
    data["ollama_model"] = ollama or ""
    write_simple_yaml(registry, data)

    print("Launching Copilot with command:", " ".join(cmd))

    subprocess.run(cmd, check=True, cwd=registry.parent, env=env)


def resolve_editor(registry: Path, editor: str | None) -> str:
    if editor:
        return editor.lower()
    files = utility_files(registry)
    return "npp" if len(files) <= 1 else "vscode"


def open_in_editor(registry: Path, editor: str | None) -> None:
    resolved = resolve_editor(registry, editor)
    entry = utility_entry(registry)

    if resolved == "npp":
        candidates = ["notepad++", "notepad++.exe", "npp"]
        command = next((candidate for candidate in candidates if shutil.which(candidate)), None)
        if not command:
            raise RuntimeError(
                "Notepad++ is not available on PATH. Use -e vscode or install Notepad++."
            )
        run([command, str(entry)])
        return

    if resolved == "vscode":
        command = shutil.which("code")
        if not command:
            raise RuntimeError("VS Code CLI 'code' is not available on PATH.")
        run([command, str(registry.parent)])
        return

    raise ValueError("Editor must be 'npp' or 'vscode'")


def mark_updated(registry: Path, copilot: bool) -> None:
    data = parse_simple_yaml(registry)
    now = dt.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
    data["updated_at"] = now
    if copilot:
        data["copilot"] = "true"
    write_simple_yaml(registry, data)


def detect_shell() -> str:
    if os.name == "nt":
        return "powershell"
    shell = Path(os.environ.get("SHELL", "")).name.lower()
    if shell in {"bash", "zsh"}:
        return shell
    return "bash"


def append_unique(path: Path, line: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    if line not in existing:
        with path.open("a", encoding="utf-8") as handle:
            if existing:
                handle.write("\n")
            handle.write(line + "\n")


def replace_profile_entry(path: Path, name: str, entry: str, shell: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    content = path.read_text(encoding="utf-8") if path.exists() else ""
    escaped_name = re.escape(name)

    if shell == "powershell":
        marked = re.compile(
            rf"(?ms)^# pbot:{escaped_name}:start\r?\n.*?"
            rf"^# pbot:{escaped_name}:end\r?\n?",
        )
        content = marked.sub("", content)
        legacy = re.compile(
            rf"(?im)^function\s+{escaped_name}\s*\{{.*?\}}\s*$"
            rf"|^Set-Alias(?:\s+-Name)?\s+{escaped_name}\b.*$"
            rf"|^New-Alias(?:\s+-Name)?\s+{escaped_name}\b.*$",
        )
    else:
        marked = re.compile(
            rf"(?ms)^# pbot:{escaped_name}:start\n.*?"
            rf"^# pbot:{escaped_name}:end\n?",
        )
        content = marked.sub("", content)
        legacy = re.compile(
            rf"(?ms)^{escaped_name}\(\)\s*\{{.*?^\}}\s*$"
            rf"|(?m)^alias\s+{escaped_name}=.*$"
            rf"|(?m)^{escaped_name}=.*$",
        )

    content = legacy.sub("", content)
    content = content.rstrip() + ("\n" if content else "")
    block = (
        f"# pbot:{name}:start\n"
        f"{entry}\n"
        f"# pbot:{name}:end\n"
    )
    path.write_text(content + block, encoding="utf-8")


def bin_dir() -> Path:
    if os.name == "nt":
        return Path.home() / ".local" / "bin"
    return Path.home() / ".local" / "bin"


def add_path_entries(entries: Iterable[Path]) -> None:
    for directory in entries:
        directory.mkdir(parents=True, exist_ok=True)
        if os.name == "nt":
            run([
                "powershell",
                "-NoProfile",
                "-Command",
                (
                    "$p=[Environment]::GetEnvironmentVariable('PATH','User');"
                    f"$d='{str(directory).replace(chr(39), chr(39)*2)}';"
                    "if (($p -split ';') -notcontains $d) "
                    "{ [Environment]::SetEnvironmentVariable('PATH', (($p.TrimEnd(';')+';'+$d).Trim(';')), 'User') }"
                ),
            ])
            os.environ["PATH"] = str(directory) + os.pathsep + os.environ.get("PATH", "")
        else:
            shell = detect_shell()
            profile = Path.home() / (".zshrc" if shell == "zsh" else ".bashrc")
            append_unique(profile, f'export PATH="{directory}:$PATH"')
            os.environ["PATH"] = str(directory) + os.pathsep + os.environ.get("PATH", "")


def install_python_path(registry: Path) -> None:
    utility_dir = registry.parent
    run([sys.executable, "-m", "pip", "install", "-e", str(utility_dir)])
    scripts_dir = Path(sysconfig.get_path("scripts"))
    add_path_entries([scripts_dir])


def install_script_path(registry: Path) -> None:
    data = parse_simple_yaml(registry)
    kind = normalize_tool_type(data.get("type", ""))
    utility_dir = registry.parent
    name = data.get("name", utility_dir.name)
    directory = bin_dir()

    if kind == "bash":
        entry = utility_dir / f"{name}.sh"
        if not entry.exists():
            entry = utility_entry(registry)
        entry.chmod(entry.stat().st_mode | 0o111)
        wrapper = directory / name
        wrapper.write_text(
            f"#!/usr/bin/env bash\nexec bash \"{entry}\" \"$@\"\n",
            encoding="utf-8",
        )
        wrapper.chmod(wrapper.stat().st_mode | 0o111)
        add_path_entries([directory])
        return

    if kind == "ps":
        entry = utility_entry(registry)
        wrapper = directory / f"{name}.cmd"
        wrapper.write_text(
            f'@echo off\r\npwsh -NoProfile -File "{entry}" %*\r\n',
            encoding="utf-8",
        )
        ps_wrapper = directory / f"{name}.ps1"
        ps_wrapper.write_text(
            f"& '{str(entry).replace(chr(39), chr(39)*2)}' @args\n",
            encoding="utf-8",
        )
        add_path_entries([directory])
        return

    install_python_path(registry)


def install_shell_alias(registry: Path, shell: str) -> None:
    data = parse_simple_yaml(registry)
    kind = normalize_tool_type(data.get("type", ""))
    name = data.get("name", registry.parent.name)
    entry = utility_entry(registry).resolve()
    utility_dir = registry.parent.resolve()

    if shell == "powershell":
        profile = run_capture([
            "pwsh",
            "-NoProfile",
            "-Command",
            "Write-Output $PROFILE",
        ])
        profile_path = Path(profile.strip())
        if kind == "python":
            cli_entry = utility_dir / "src" / name / "cli.py"
            if not cli_entry.exists():
                cli_entry = entry
            escaped = str(cli_entry.resolve()).replace("'", "''")
            line = f"function {name} {{ & '{escaped}' @args }}"
            if cli_entry.suffix == ".py":
                escaped_python = str(cli_entry.resolve()).replace("'", "''")
                line = f"function {name} {{ python '{escaped_python}' @args }}"
        elif kind == "bash":
            escaped = str(entry).replace("'", "''")
            line = f"function {name} {{ bash '{escaped}' @args }}"
        else:
            escaped = str(entry).replace("'", "''")
            line = f"function {name} {{ & '{escaped}' @args }}"
        replace_profile_entry(profile_path, name, line, "powershell")
        return

    if shell in {"bash", "zsh"}:
        profile = Path.home() / (".zshrc" if shell == "zsh" else ".bashrc")
        if kind == "python":
            cli_entry = utility_dir / "src" / name / "cli.py"
            if not cli_entry.exists():
                cli_entry = entry
            line = f'{name}() {{ python "{cli_entry.resolve()}" "$@"; }}'
        elif kind == "bash":
            line = f'{name}() {{ bash "{entry}" "$@"; }}'
        else:
            line = f'{name}() {{ pwsh -NoProfile -File "{entry}" "$@"; }}'
        replace_profile_entry(profile, name, line, shell)
        return

    raise ValueError("Shell must be 'powershell', 'bash', or 'zsh'")


def run_capture(cmd: List[str]) -> str:
    return subprocess.run(
        cmd,
        check=True,
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    ).stdout


def mark_installed(registry: Path, method: str, shell: str | None) -> None:
    data = parse_simple_yaml(registry)
    now = dt.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
    data["installed"] = "true"
    data["installed_method"] = method
    if shell:
        data["installed_shell"] = shell
    data["installed_at"] = now
    write_simple_yaml(registry, data)


def confirm_reinstall(registry: Path, method: str, force: bool) -> bool:
    data = parse_simple_yaml(registry)
    name = data.get("name", registry.parent.name)

    if data.get("installed", "").lower() != "true":
        return True

    previous_method = data.get("installed_method")
    previous_shell = data.get("installed_shell")
    details = []
    if previous_method:
        details.append(f"method: {previous_method}")
    if previous_shell:
        details.append(f"shell: {previous_shell}")
    suffix = f" ({', '.join(details)})" if details else ""

    if force:
        print(f"Reinstalling utility '{name}' via {method}{suffix}.")
        return True

    answer = input(
        f"Utility '{name}' is already installed{suffix}. Reinstall via {method}? [y/N]: "
    ).strip().lower()
    if answer in {"y", "yes"}:
        return True

    print(f"Skipped utility '{name}'.")
    return False


def cmd_add(args: argparse.Namespace) -> None:
    tool_type = normalize_tool_type(args.tool_type)
    dispatch_add(tool_type, args.path_to_script, args.name, args.copilot)

    source = Path(args.path_to_script)
    name = sanitize_name(args.name or source.stem)
    registry = find_registry_by_name(name)
    if args.copilot:
        initial = args.prompt or ask_for_prompt("Adapt and add", parse_simple_yaml(registry).get("name", name))
        launch_copilot(
            registry,
            initial,
            "Adapt and add",
            model=args.model,
            ollama=args.ollama,
            offline=args.offline,
            reasoning_effort=args.reasoning_effort,
        )


def cmd_new(args: argparse.Namespace) -> None:
    tool_type = normalize_tool_type(args.tool_type)
    name = args.name
    if not name:
        stamp = dt.datetime.utcnow().strftime("%Y%m%d%H%M%S")
        name = f"{tool_type}_tool_{stamp}"

    if args.copilot:
        description = args.prompt or ask_for_prompt("Create", name)
        classification = classify_scope(
            description,
            args.decision_model,
            args.ollama,
            args.offline,
        )
        if classification == "app":
            raise RuntimeError(
                "This description is closer to an app than a utility. "
                "Create it as a separate project rather than adding a new utility."
            )
        args.prompt = description

    dispatch_new(tool_type, name, args.copilot, args.force)

    if args.copilot:
        registry = find_registry_by_name(name)
        launch_copilot(
            registry,
            args.prompt,
            "Create or complete",
            model=args.model,
            ollama=args.ollama,
            offline=args.offline,
            reasoning_effort=args.reasoning_effort,
        )


def cmd_update(args: argparse.Namespace) -> None:
    if args.name:
        targets = [find_registry_by_name(args.name)]
    else:
        registries = find_registries()
        if not registries:
            raise ValueError("No utilities found.")
        if len(registries) == 1:
            targets = registries
        else:
            names = ", ".join(parse_simple_yaml(path).get("name", path.parent.name) for path in registries)
            raise ValueError(f"Specify one utility name. Available: {names}")

    for registry in targets:
        data = parse_simple_yaml(registry)
        marked_copilot = data.get("copilot", "").lower() == "true"
        force_editor = getattr(args, "force_editor", False) or args.editor is not None
        use_copilot = (marked_copilot or args.copilot) and not force_editor
        mark_updated(registry, args.copilot)

        if use_copilot:
            launch_copilot(
                registry,
                args.prompt,
                "Update",
                model=args.model,
                ollama=args.ollama,
                offline=args.offline,
                reasoning_effort=args.reasoning_effort,
            )
        else:
            open_in_editor(registry, args.editor)
        print(f"Updated {registry.relative_to(REPO_ROOT)}")


def choose_install_method(args: argparse.Namespace) -> str:
    if args.method:
        return args.method.lower()
    print("Choose an installation method:")
    print("1. Add each utility to PATH")
    print("2. Create functions/aliases in the selected shell")
    choice = input("Selection [1/2]: ").strip()
    if choice == "1":
        return "path"
    if choice == "2":
        return "shell"
    raise ValueError("Choose 1 or 2.")


def cmd_install(args: argparse.Namespace) -> None:
    method = choose_install_method(args)
    shell = args.shell.lower() if args.shell else detect_shell()
    if shell == "pwsh":
        shell = "powershell"

    if args.target == "all":
        targets = find_registries()
    elif args.target in {"python", "bash", "ps"}:
        category = "powershell" if args.target == "ps" else args.target
        base = REPO_ROOT / "utilities" / category
        targets = sorted(base.glob("*/utility.yaml"))
        if args.name:
            targets = [target for target in targets if target.parent.name == args.name]
    else:
        targets = [find_registry_by_name(args.target)]

    if not targets:
        raise ValueError("No matching utilities found.")

    for registry in targets:
        if not confirm_reinstall(registry, method, args.force):
            continue
        if method == "path":
            install_script_path(registry)
        elif method == "shell":
            install_shell_alias(registry, shell)
        else:
            raise ValueError("Installation method must be 'path' or 'shell'")
        mark_installed(registry, method, shell if method == "shell" else None)
        print(f"Installed {parse_simple_yaml(registry).get('name', registry.parent.name)} via {method}")


def cmd_models(args: argparse.Namespace) -> None:
    print("Model presets:")
    for alias, model_id in MODEL_PRESETS.items():
        print(f"  {alias:<16} {model_id}")
    print()
    print("Ollama:")
    print("  pbot new python demo --copilot --ollama granite4.2:3b")
    print("  pbot new python demo --copilot --ollama gemma4:e2b")


def cmd_scope(args: argparse.Namespace) -> None:
    classification = classify_scope(
        args.prompt,
        args.decision_model,
        args.ollama,
        args.offline,
    )
    print(classification)


def cmd_list(args: argparse.Namespace) -> None:
    registries = find_registries()
    if not registries:
        print("No utilities found.")
        return

    print(f"{'NAME':<24} {'TYPE':<12} {'COPILOT':<8} {'INSTALLED':<10} PATH")
    for registry in registries:
        data = parse_simple_yaml(registry)
        name = data.get("name", registry.parent.name)
        kind = data.get("type", "unknown")
        copilot = data.get("copilot", "false")
        installed = data.get("installed", "false")
        print(
            f"{name:<24} {kind:<12} {copilot:<8} {installed:<10} "
            f"{registry.parent.relative_to(REPO_ROOT)}"
        )


def cmd_remove(args: argparse.Namespace) -> None:
    registry = find_registry_by_name(args.name)
    utility_dir = registry.parent.resolve()
    data = parse_simple_yaml(registry)

    if not args.force:
        answer = input(
            f"Remove utility '{args.name}' and delete {utility_dir.relative_to(REPO_ROOT)}? [y/N]: "
        ).strip().lower()
        if answer not in {"y", "yes"}:
            print("Removal cancelled.")
            return

    if utility_dir == REPO_ROOT or REPO_ROOT not in utility_dir.parents:
        raise RuntimeError("Refusing to remove a directory outside the repository.")

    shutil.rmtree(utility_dir)
    print(f"Removed utility '{data.get('name', args.name)}'")


def add_prompt_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("-p", "--prompt", help="Initial Copilot prompt")
    parser.add_argument("-m", "--model", help="Copilot model ID or preset: haiku, sonnet, terra, luna, mai-flash")
    parser.add_argument(
        "--ollama",
        metavar="MODEL",
        help="Use a local Ollama model by name (for example granite4.2:3b)",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Disable network access for a local or BYOK provider",
    )
    parser.add_argument(
        "--reasoning-effort",
        choices=["none", "minimal", "low", "medium", "high", "xhigh", "max"],
        help="Optional Copilot reasoning effort",
    )
    parser.add_argument(
        "--decision-model",
        help="Model preset/ID used only for utility-vs-app scope decisions (default: haiku)",
    )


def add_common_generation_arguments(parser: argparse.ArgumentParser) -> None:
    add_prompt_argument(parser)
    parser.add_argument(
        "--force-editor",
        action="store_true",
        help="Open the utility in an editor instead of launching Copilot",
    )
    parser.add_argument("-e", "--editor", choices=["npp", "vscode"], help="Editor for manual updates")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="pbot utility manager")
    sub = parser.add_subparsers(dest="command", required=True)

    add_p = sub.add_parser("add", help="Add a utility from an existing script")
    add_p.add_argument("tool_type", choices=["python", "bash", "ps"])
    add_p.add_argument("path_to_script")
    add_p.add_argument("name", nargs="?")
    add_p.add_argument("--copilot", action="store_true")
    add_prompt_argument(add_p)
    add_p.set_defaults(func=cmd_add)

    update_p = sub.add_parser("update", aliases=["edit"], help="Update or manually edit an existing utility")
    update_p.add_argument("name", nargs="?")
    update_p.add_argument("--copilot", action="store_true")
    add_common_generation_arguments(update_p)
    update_p.set_defaults(func=cmd_update)

    new_p = sub.add_parser("new", help="Create a new utility")
    new_p.add_argument("tool_type", choices=["python", "bash", "ps"])
    new_p.add_argument("name", nargs="?")
    new_p.add_argument("--copilot", action="store_true")
    new_p.add_argument("-f", "--force", action="store_true", help="Overwrite an existing utility")
    add_prompt_argument(new_p)
    new_p.set_defaults(func=cmd_new)

    install_p = sub.add_parser("install", help="Install utilities")
    install_p.add_argument("target", nargs="?", default="all")
    install_p.add_argument("name", nargs="?")
    install_p.add_argument("-m", "--method", choices=["path", "shell"], help="PATH or shell alias/function")
    install_p.add_argument("-s", "--shell", choices=["powershell", "pwsh", "bash", "zsh"], help="Selected shell")
    install_p.add_argument("-f", "--force", action="store_true", help="Reinstall existing utilities without confirmation")
    install_p.set_defaults(func=cmd_install)

    models_p = sub.add_parser("models", help="List suggested model presets")
    models_p.set_defaults(func=cmd_models)

    scope_p = sub.add_parser("scope", help="Classify a description as utility or app")
    scope_p.add_argument("prompt")
    scope_p.add_argument("--decision-model", help="Model preset/ID for the scope decision")
    scope_p.add_argument("--ollama", metavar="MODEL", help="Use a local Ollama model")
    scope_p.add_argument("--offline", action="store_true", help="Disable Copilot network access")
    scope_p.set_defaults(func=cmd_scope)

    list_p = sub.add_parser("list", help="List all registered utilities")
    list_p.set_defaults(func=cmd_list)

    remove_p = sub.add_parser("remove", help="Delete a registered utility")
    remove_p.add_argument("name", help="Utility name")
    remove_p.add_argument("-f", "--force", action="store_true", help="Delete without confirmation")
    remove_p.set_defaults(func=cmd_remove)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
