param(
    [Parameter(Mandatory = $true)]
    [string]$Path,
    [string]$Name,
    [switch]$Copilot
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $Path -PathType Leaf)) {
    throw "Script path not found: $Path"
}

if (-not $Name) {
    $Name = [System.IO.Path]::GetFileNameWithoutExtension($Path)
}

$Name = $Name.ToLower()
$Name = $Name -replace '[^a-z0-9_]', '_'
$Name = $Name -replace '_+', '_'
if ($Name -notmatch '^[a-z]') {
    $Name = "tool_$Name"
}

$root = Join-Path "utilities/powershell" $Name
$scriptPath = Join-Path $root "$Name.ps1"

if (Test-Path $root) {
    throw "Utility '$Name' already exists at $root"
}

New-Item -ItemType Directory -Path $root -Force | Out-Null
Copy-Item -Path $Path -Destination $scriptPath -Force

$readme = @"
# $Name

## Usage

```powershell
pwsh ./$scriptPath
```

## Source

Imported from $Path.
"@

$copilotValue = if ($Copilot) { "true" } else { "false" }
$registry = @"
name: $Name
type: powershell
entry: $Name.ps1
copilot: $copilotValue
created_by: add
source_path: $Path
installed: false
"@

Set-Content -Path (Join-Path $root "README.md") -Value $readme -Encoding utf8
Set-Content -Path (Join-Path $root "utility.yaml") -Value $registry -Encoding utf8

Write-Host "Added PowerShell utility: $root"
