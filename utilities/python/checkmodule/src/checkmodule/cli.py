"""CLI for checkmodule utility."""

import sys
import importlib.util


def check_module(module_name):
    """
    Check if a module can be imported.
    
    Args:
        module_name: The name of the module to check
        
    Returns:
        tuple: (success, message) where success is True if module exists and can be imported
    """
    try:
        spec = importlib.util.find_spec(module_name)
        if spec is None:
            return False, f"Module '{module_name}' not found"
        
        # Try to actually import it to ensure it's fully importable
        __import__(module_name)
        return True, f"Module '{module_name}' found and importable"
    except ImportError as e:
        return False, f"Module '{module_name}' found but cannot be imported: {e}"
    except ValueError as e:
        return False, f"Invalid module name '{module_name}': {e}"
    except Exception as e:
        return False, f"Error checking module '{module_name}': {e}"


def main() -> None:
    """Main entry point for the checkmodule CLI."""
    if len(sys.argv) < 2:
        print("Usage: checkmodule <module_name> [module_name2 ...]")
        print("\nCheck if one or more Python modules can be imported.")
        print("Returns 0 if all modules are found and importable, 1 otherwise.")
        sys.exit(1)
    
    module_names = sys.argv[1:]
    all_ok = True
    
    for module_name in module_names:
        success, message = check_module(module_name)
        status = "[OK]" if success else "[FAIL]"
        print(f"{status} {message}")
        if not success:
            all_ok = False
    
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
