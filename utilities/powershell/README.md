# PowerShell Utilities

Scripts in this folder:

- `new.ps1`: scaffold a PowerShell utility.
- `add.ps1`: import an existing PowerShell script as a utility.
- `install.ps1`: prepare one or all PowerShell utilities.

Examples:

```powershell
pwsh -NoProfile -File ./utilities/powershell/new.ps1 -Name my_tool
pwsh -NoProfile -File ./utilities/powershell/add.ps1 -Path ./path/to/script.ps1 -Name my_tool
pwsh -NoProfile -File ./utilities/powershell/install.ps1 -Target all
```
