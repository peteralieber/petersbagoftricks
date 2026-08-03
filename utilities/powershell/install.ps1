param(
    [string]$Target = "all",
    [string]$Name
)

$ErrorActionPreference = "Stop"

function Read-Registry {
    param([string]$RegistryPath)

    $data = @{}
    if (-not (Test-Path $RegistryPath)) {
        return $data
    }

    Get-Content $RegistryPath | ForEach-Object {
        $line = $_.Trim()
        if (-not $line -or $line.StartsWith("#") -or -not $line.Contains(":")) {
            return
        }
        $parts = $line.Split(":", 2)
        $data[$parts[0].Trim()] = $parts[1].Trim()
    }

    return $data
}

function Write-Registry {
    param(
        [string]$RegistryPath,
        [hashtable]$Data
    )

    $lines = @()
    foreach ($key in $Data.Keys) {
        $lines += "{0}: {1}" -f $key, $Data[$key]
    }
    Set-Content -Path $RegistryPath -Value ($lines -join "`n") -Encoding utf8
}

function Install-One {
    param([string]$UtilityDir)

    if (-not (Test-Path $UtilityDir -PathType Container)) {
        throw "Utility directory not found: $UtilityDir"
    }

    $name = Split-Path $UtilityDir -Leaf
    $scriptPath = Join-Path $UtilityDir "$name.ps1"
    if (-not (Test-Path $scriptPath -PathType Leaf)) {
        throw "Missing utility script: $scriptPath"
    }

    Write-Host "Prepared PowerShell utility: $name"

    $registryPath = Join-Path $UtilityDir "utility.yaml"
    $registry = Read-Registry -RegistryPath $registryPath
    if ($registry.Count -gt 0) {
        $registry["installed"] = "true"
        $registry["installed_at"] = [DateTime]::UtcNow.ToString("s") + "Z"
        Write-Registry -RegistryPath $registryPath -Data $registry
    }
}

if ($Target -eq "all") {
    Get-ChildItem -Path "utilities/powershell" -Directory | ForEach-Object {
        Install-One -UtilityDir $_.FullName
    }
    Write-Host "PowerShell utility installation pass complete."
    exit 0
}

if ($Target -eq "ps" -or $Target -eq "powershell") {
    if ($Name) {
        Install-One -UtilityDir (Join-Path "utilities/powershell" $Name)
    }
    else {
        Get-ChildItem -Path "utilities/powershell" -Directory | ForEach-Object {
            Install-One -UtilityDir $_.FullName
        }
    }
    Write-Host "PowerShell utility installation pass complete."
    exit 0
}

Install-One -UtilityDir (Join-Path "utilities/powershell" $Target)
Write-Host "PowerShell utility installation pass complete."
