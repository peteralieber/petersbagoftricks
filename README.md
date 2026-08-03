# Peter's Bag of Tricks

A practical repository of small scripts and utilities.

## Layout

- `utilities/python/`: Python utility folders plus `new.py`, `add.py`, `install.py`.
- `utilities/bash/`: Bash utility folders plus `new.sh`, `add.sh`, `install.sh`.
- `utilities/powershell/`: PowerShell utility folders plus `new.ps1`, `add.ps1`, `install.ps1`.
- `pbot.py`: Cross-platform utility manager.

## Preferred Workflow

Use `pbot.py` as the primary interface for creating, importing, updating, and installing utilities.

## pbot Commands

```powershell
python ./pbot.py new <python|bash|ps> [name] [--copilot]
python ./pbot.py add <python|bash|ps> <path-to-script> [name] [--copilot]
python ./pbot.py update [name] [--copilot]
python ./pbot.py install [all|python|bash|ps|<name>] [name]
```

## Registry

Each utility folder contains a flat `utility.yaml` file used by `pbot.py`.

## Naming

- Prefer `snake_case` utility names.
- Keep one utility per directory.
- Include a short README in each utility directory.
