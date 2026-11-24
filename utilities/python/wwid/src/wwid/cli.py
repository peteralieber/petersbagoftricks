import json
import os
import sys
from datetime import datetime
from pathlib import Path


def get_state_file() -> Path:
    """Get the path to the wwid state file."""
    state_dir = Path.home() / ".wwid"
    state_dir.mkdir(exist_ok=True)
    return state_dir / "state.json"


def load_state() -> dict:
    """Load current state from file."""
    state_file = get_state_file()
    if state_file.exists():
        try:
            with open(state_file) as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return {"tasks": [], "current": None}
    return {"tasks": [], "current": None}


def save_state(state: dict) -> None:
    """Save state to file."""
    state_file = get_state_file()
    with open(state_file, "w") as f:
        json.dump(state, f, indent=2)


def add_task(task: str) -> None:
    """Add a new task to the history."""
    state = load_state()
    state["current"] = {
        "task": task,
        "timestamp": datetime.now().isoformat(),
        "directory": os.getcwd()
    }
    state["tasks"].insert(0, state["current"])
    # Keep only last 50 tasks
    state["tasks"] = state["tasks"][:50]
    save_state(state)
    print(f"[OK] Task saved: {task}")


def show_current() -> None:
    """Show the current task."""
    state = load_state()
    if state["current"]:
        task = state["current"]
        print(f"Currently doing: {task['task']}")
        print(f"Started: {task['timestamp']}")
        print(f"Directory: {task['directory']}")
    else:
        print("No task recorded yet. Use 'wwid <task>' to start.")


def show_history(limit: int = 10) -> None:
    """Show task history."""
    state = load_state()
    tasks = state["tasks"][:limit]
    
    if not tasks:
        print("No task history.")
        return
    
    print(f"Recent tasks (last {min(limit, len(tasks))}):")
    for i, task in enumerate(tasks, 1):
        timestamp = task["timestamp"].split("T")[0]
        print(f"{i}. [{timestamp}] {task['task']}")


def clear_history() -> None:
    """Clear all task history."""
    save_state({"tasks": [], "current": None})
    print("[OK] Task history cleared.")


def main() -> None:
    """Main entry point for wwid utility."""
    if len(sys.argv) < 2:
        show_current()
        return
    
    command = sys.argv[1]
    
    if command in ["--help", "-h", "help"]:
        print("""wwid - What Was I Doing?
        
Usage:
  wwid                     Show current task
  wwid <task>              Record a new task
  wwid --history [N]       Show task history (default: 10)
  wwid --clear            Clear all task history
  wwid --help             Show this help
        """)
    elif command in ["--history", "-H", "history"]:
        limit = int(sys.argv[2]) if len(sys.argv) > 2 else 10
        show_history(limit)
    elif command in ["--clear", "-c", "clear"]:
        clear_history()
    else:
        # Everything else is treated as a task
        task = " ".join(sys.argv[1:])
        add_task(task)


if __name__ == "__main__":
    main()
