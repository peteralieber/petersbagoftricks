# Peter's Bag of Tricks

A practical repository of small scripts and utilities.

## Layout

- `utilities/python/`: Python utility folders plus `new.py`, `add.py`, `install.py`.
- `utilities/bash/`: Bash utility folders plus `new.sh`, `add.sh`, `install.sh`.
- `utilities/powershell/`: PowerShell utility folders plus `new.ps1`, `add.ps1`, `install.ps1`.
- `pbot.py`: Cross-platform utility manager.

## Preferred Workflow

Use `pbot.py` as the primary interface for creating, importing, updating, and installing utilities.

You can run the manager through `uv` or install it as a command:

```powershell
uv run pbot --help
uv tool install .
pbot --help
```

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
python ./pbot.py update|edit [name] [--copilot] [--force-editor] [-p|--prompt <text>] [-e|--editor npp|vscode]
python ./pbot.py install [all|python|bash|ps|<name>] [name] [-m|--method path|shell] [-s|--shell powershell|bash|zsh] [-f|--force]
python ./pbot.py models
python ./pbot.py scope "<description>" [--decision-model haiku] [--ollama <model>] [--offline]
python ./pbot.py list
python ./pbot.py remove <name> [-f|--force]
```

Use `pbot new ... -f` or `pbot new ... --force` to replace an existing utility directory with a fresh scaffold.

## Copilot models

Copilot-enabled utility workflows accept `-m|--model` or `--ollama`:

```powershell
python ./pbot.py models
python ./pbot.py new python csv_summary --copilot -p "Create a CSV summary tool" --model haiku
python ./pbot.py update csv_summary --copilot -p "Add JSON output" --model sonnet
python ./pbot.py new python folder_digest --copilot --ollama granite4.2:3b --offline
```

Preset aliases:

| Alias | Suggested use |
| --- | --- |
| `haiku` | Fast, low-cost utility generation and default scope decisions |
| `sonnet` | Mid-tier generation or updates when a utility needs more code reasoning |
| `terra` | Mid/high coding option for difficult utility implementation |
| `luna` | Mid/high coding option for structured or complex utilities |
| `mai-flash` | Local/edge coding option for offline or latency-sensitive testing |

Raw Copilot model IDs may also be supplied to `--model`. Ollama models use `--ollama <name>` and `ollama list` provides the downloaded model names. The scope decision uses `haiku` by default and can be overridden with `--decision-model`.

Before a `new --copilot` workflow is scaffolded, Copilot classifies the description as a focused utility or a larger app. App-like requests stop with guidance to create a separate project.

### Interactive Copilot session policy

`new --copilot`, `add --copilot`, and `update --copilot` start an inline Copilot session in autopilot/auto-permission mode:

- The utility folder is the working directory.
- `--trust-folder` is omitted because this CLI build only supports it with non-interactive `-p` mode.
- File writes are available within the utility folder.
- The complete repository is added as a read context.
- Web and URL access is permitted.
- When Copilot exits, the invoking shell remains in the directory where `pbot` was started.

For shell-profile installation, functions and aliases use absolute paths to the repository utility entrypoint. They work without a current working directory inside this repository.

Reinstalling an installed utility requires confirmation unless `-f/--force` is supplied. It reports the previous install method and shell when available.

When reinstalling a shell-profile function or alias, `pbot` removes the existing `pbot:<name>` profile block first, then adds the updated absolute-path entry. Legacy unmarked definitions for the same name are also replaced when recognized.

### Suggested model testing

Start with these comparisons:

| Test | Decision model | Generation model | Prompt |
| --- | --- | --- | --- |
| Scope accuracy | `haiku` | none | Rename image files by capture date |
| App rejection | `haiku` | none | Build a task manager with accounts, database, and admin dashboard |
| Simple utility | `haiku` | `mai-flash` or `granite4.2:3b` | Create a CSV row-count and column-summary command |
| Moderate utility | `haiku` | `sonnet` or `granite4.2:8b` | Convert JSON records to CSV with configurable nested fields |
| Complex utility | `sonnet` | `terra` or `luna` | Scan PowerShell scripts and report risky commands with examples |

Commands:

```powershell
python ./pbot.py scope "Rename image files by capture date" --decision-model haiku
python ./pbot.py scope "Build a task manager with accounts, database, and admin dashboard" --decision-model haiku
python ./pbot.py new python csv_summary --copilot -p "Create a CSV row-count and column-summary command" --model haiku
python ./pbot.py new python csv_summary --copilot -p "Create a CSV row-count and column-summary command" --model sonnet
python ./pbot.py new python csv_summary --copilot -p "Create a CSV row-count and column-summary command" --ollama granite4.2:3b --offline
```

For Ollama tests, run `ollama list`, use a downloaded model name, and ensure it supports tool calling. Compare success rate, code correctness, prompt time, and whether the model remains inside the utility scope. Keep the 3B model first; move to 8B or a hosted mid-tier model if tool calls or multi-file reasoning fail.

## Registry

Each utility folder contains a flat `utility.yaml` file used by `pbot.py`.

## Naming

- Prefer `snake_case` utility names.
- Keep one utility per directory.
- Include a short README in each utility directory.
