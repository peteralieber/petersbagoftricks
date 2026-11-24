# AGENTS.md

This repository is a collection of small scripts and utilities plus scaffolding tools for creating, importing, maintaining, and installing new ones.

Use `pbot.py` as the primary cross-platform interface. Prefer existing project conventions and utility registries over introducing a second workflow.

## Repository layout

- `pbot.py` - the cross-platform utility manager.
- `utilities/python/` - Python utility scaffolds and utilities.
- `utilities/bash/` - Bash utility scaffolds and utilities.
- `utilities/powershell/` - PowerShell utility scaffolds and utilities.
- Each utility directory uses `utility.yaml` to record its name, type, source, Copilot setting, and installation state.
- Utility names should be stable, lowercase, and use snake_case.

## Supported use cases

### 1. Create a new utility or script

Use the `new` workflow when there is no existing implementation to import:

```text
pbot new <python|bash|ps> [name] [--copilot] [-p|--prompt <text>]
```

Add `-f`/`--force` to overwrite an existing utility directory with a new scaffold. Without it, existing utilities must not be overwritten.

Generation supports `-m|--model`, `--decision-model`, `--ollama`, `--offline`, and `--reasoning-effort`.

Before Copilot scaffolding starts, run a scope decision using the decision model (default: `haiku`). Stop an app-like request and recommend a separate project.

The workflow creates a utility directory in the matching language category, a working entry point, a README, and `utility.yaml`.

`--copilot` means Copilot is used to generate or modify the tool based on a prompt. It does not mean the resulting utility is required to call an LLM at runtime. Supplying `-p`/`--prompt` provides the initial generation instructions. If no prompt is supplied, the workflow should ask for the desired behavior.

Use `-m`/`--model` to select a model preset or raw model ID. Use `--ollama <model>` to run through the local Ollama OpenAI-compatible endpoint, and `--offline` to prevent Copilot network access. Utility scope decisions use `haiku` by default; override them with `--decision-model`.

For Copilot generation and update sessions, launch inline with `-i` in autopilot mode with auto-permissions. Do not combine `--trust-folder` with `-i`; this CLI build documents `--trust-folder` as prompt-mode-only. Allow file operations in the utility folder, read access to the whole repository, and web/URL access. The Copilot process must run in the utility folder so it edits only that utility, while shell control returns to the directory from which `pbot` was invoked.

### 2. Add an existing utility or script

Use the `add` workflow when a script already exists elsewhere:

```text
pbot add <python|bash|ps> <path-to-script> [name] [--copilot] [-p|--prompt <text>]
```

The workflow imports or wraps the existing implementation inside this repository, preserves it as a utility, and creates its utility metadata and documentation. It must report when a target name or directory already exists instead of overwriting work silently.

If `--copilot` is supplied, Copilot may adapt or package the existing script according to `-p`/`--prompt`; otherwise, copying/importing should preserve the original behavior as closely as possible.

### 3. Update an existing utility

Use the `update` workflow to change a registered utility:

```text
pbot update|edit [name] [--copilot] [--force-editor] [-p|--prompt <text>] [-e|--editor npp|vscode]
```

`edit` is an alias for `update`. Use `--force-editor` to manually edit even a Copilot-marked utility. Supplying `-e/--editor npp|vscode` also forces manual editor mode and selects the editor.

If `name` is omitted, only apply the broad update behavior when explicitly supported; otherwise, require or select a singular utility. Updating utility metadata should not by itself replace editor or code-generation behavior.

For a utility marked `copilot: true` or invoked with `--copilot`, launch Copilot with an initial prompt asking it to update that singular tool, then ask the user what they want changed. `-p`/`--prompt` can prefill that request.

For utilities not marked for Copilot, open the utility in an editor:

- `-e npp` opens Notepad++.
- `-e vscode` opens Visual Studio Code.
- Default to Notepad++ for a single-file utility or script.
- Default to Visual Studio Code for a utility containing multiple files.

The update workflow should identify the utility's entry point and relevant project files, keep `utility.yaml` accurate, and not change unrelated utilities.

### Remove a utility

Use `pbot remove <name>` to delete one registered utility directory. By default, require confirmation; `-f`/`--force` skips confirmation. Refuse paths outside the repository.

### 4. Install utilities into the environment

Use `install` to make utilities available to the selected environment:

```text
pbot install [all|python|bash|ps|<name>] [name] [-m|--method path|shell] [-s|--shell powershell|bash|zsh] [-f|--force]
```

Installation should offer a selection rather than silently choosing a method:

- Add the utility to `PATH`, or
- Create a shell function or alias in the selected environment/shell.

The implementation must support the operating system and shell in use, including PowerShell, Bash, and common Windows launch environments. Installation should:

- Be repeatable and avoid duplicate entries.
- Clearly distinguish user-level and system-level changes.
- Record installation state and timestamp in `utility.yaml` where applicable.
- Install only the requested utility or category, except for `all`.

Shell-profile installations must use absolute paths to utility entrypoints. Do not generate functions that depend on repository-relative paths or the current working directory.

Before reinstalling an utility already marked as installed, stop and ask for confirmation unless `-f`/`--force` is supplied. Report the previous installation method and shell when known.

Before reinstalling a shell-profile function or alias, remove the existing `pbot:<name>` block and replace it with the new absolute-path entry. Remove recognized legacy unmarked definitions with the same name rather than appending duplicates.

## Scaffolding rules

- Keep language-specific behavior in the corresponding `utilities/<type>/` scripts.
- Keep cross-language discovery and dispatch in `pbot.py`.
- Preserve one utility per directory.
- Include a short README for each utility.
- Use `utility.yaml` for durable registry metadata.
- Make each workflow usable independently as well as through `pbot.py`.
- Do not treat `--copilot` as a runtime API requirement. It is a creation/update workflow signal.

## Documentation and implementation status

Descriptions in this file describe the intended user experience. The current implementation may implement only part of it; when extending the repository, update code and documentation together and call out mismatches explicitly rather than silently changing the contract.
