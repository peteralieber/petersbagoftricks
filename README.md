# Peter's Bag of Tricks

A practical repository of small scripts and utilities.

## Layout

- `utilities/python/`: Python utility folders plus `new.py`, `add.py`, `install.py`.
- `utilities/bash/`: Bash utility folders plus `new.sh`, `add.sh`, `install.sh`.
- `utilities/powershell/`: PowerShell utility folders plus `new.ps1`, `add.ps1`, `install.ps1`.
- `pbot.py`: Cross-platform utility manager.

## Preferred Workflow

Use `pbot.py` as the primary interface for creating, importing, updating, and installing utilities.

The intended workflows are:

1. **New utility/script:** scaffold a utility for Python, Bash, or PowerShell.
2. **Add existing:** import an existing script and register it in this repository.
3. **Update existing:** launch Copilot for `--copilot` utilities and ask what to change; otherwise open the utility in Notepad++ or Visual Studio Code.
4. **Install:** add utilities to `PATH` or create shell functions/aliases in the selected environment.

See `AGENTS.md` for the complete repository conventions and intended command behavior.

## pbot Commands

```powershell
python ./pbot.py new <python|bash|ps> [name] [--copilot] [-p|--prompt <text>]
python ./pbot.py add <python|bash|ps> <path-to-script> [name] [--copilot] [-p|--prompt <text>]
python ./pbot.py update [name] [--copilot] [-p|--prompt <text>] [-e|--editor npp|vscode]
python ./pbot.py install [all|python|bash|ps|<name>] [name] [-m|--method path|shell] [-s|--shell powershell|bash|zsh]
```

## Registry

Each utility folder contains a flat `utility.yaml` file used by `pbot.py`.

## Naming

- Prefer `snake_case` utility names.
- Keep one utility per directory.
- Include a short README in each utility directory.
