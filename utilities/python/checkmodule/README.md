# checkmodule

A command-line utility to check if Python modules can be imported.

## Usage

```bash
checkmodule <module_name> [module_name2 ...]
```

## Examples

```bash
# Check a single module
checkmodule os

# Check multiple modules
checkmodule numpy pandas matplotlib

# Check a submodule
checkmodule xml.etree.ElementTree
```

## Output

The utility will print a status for each module:
- `[OK] Module 'name' found and importable` - Module is available
- `[FAIL] Module 'name' not found` - Module does not exist
- `[FAIL] Module 'name' found but cannot be imported: ...` - Module exists but has import errors

## Exit Code

- Returns 0 if all modules are found and importable
- Returns 1 if any module cannot be imported or is not found

## Notes

This utility tests actual module importability, not just availability. It will catch import errors and dependency issues that would occur when importing the module in Python.

