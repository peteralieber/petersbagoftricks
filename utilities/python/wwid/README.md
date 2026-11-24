# wwid

**What Was I Doing?** - A lightweight task tracking utility for developers.

Quickly save and recall what you're working on. Perfect for developers who context-switch frequently or need to remember their last tasks.

## Installation

```powershell
# From repository root
pbot install wwid
```

## Usage

### Show current task
```powershell
wwid
```

### Record a new task
```powershell
wwid fixing the login bug
wwid "implementing new API endpoint"
```

### Show task history
```powershell
wwid --history        # Shows last 10 tasks
wwid --history 20     # Shows last 20 tasks
```

### Clear history
```powershell
wwid --clear
```

### Show help
```powershell
wwid --help
```

## Features

- **Persistent Storage**: Tasks are saved to `~/.wwid/state.json`
- **Task History**: Keeps up to 50 recent tasks
- **Directory Tracking**: Records the directory where each task was created
- **Timestamps**: Each task includes creation time

## Notes

Tasks are stored locally in your home directory and can be accessed from anywhere in your terminal.

