param(
    [Parameter(Mandatory = $true)]
    [string]$Name,
    [switch]$Copilot,
    [switch]$Force
)

$ErrorActionPreference = "Stop"

if ($Name -notmatch '^[a-z][a-z0-9_]*$') {
    throw "Name must be snake_case and start with a letter."
}

$root = Join-Path "utilities/powershell" $Name
$scriptPath = Join-Path $root "$Name.ps1"

if (Test-Path $root) {
    if (-not $Force) {
        throw "Utility '$Name' already exists at $root"
    }
    Remove-Item -LiteralPath $root -Recurse -Force
}

New-Item -ItemType Directory -Path $root -Force | Out-Null

$script = @"
param(
    [string]`$InputValue = "example"
)

Write-Host "$Name running with input: `$InputValue"
"@

$readme = @"
# $Name

## Usage

```powershell
pwsh ./$scriptPath -InputValue test
```

## Notes

Describe what this utility does.
"@

$copilotValue = if ($Copilot) { "true" } else { "false" }
$registry = @"
name: $Name
type: powershell
entry: $Name.ps1
copilot: $copilotValue
created_by: new
source_path:
installed: false
"@

Set-Content -Path $scriptPath -Value $script -Encoding utf8
Set-Content -Path (Join-Path $root "README.md") -Value $readme -Encoding utf8
Set-Content -Path (Join-Path $root "utility.yaml") -Value $registry -Encoding utf8

Write-Host "Created PowerShell utility scaffold: $root"
