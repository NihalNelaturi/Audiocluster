param(
    [string]$CheckpointUrl = "",
    [string]$CheckpointFileName = "BEATs_iter3_plus_AS2M_finetuned_on_AS2M_cpt2.pt",
    [switch]$Force
)

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Split-Path -Parent $ScriptDir
$BeatsDir = Join-Path $BackendDir "models\beats"

$Sources = @{
    "BEATs.py" = "https://raw.githubusercontent.com/microsoft/unilm/master/beats/BEATs.py"
    "backbone.py" = "https://raw.githubusercontent.com/microsoft/unilm/master/beats/backbone.py"
    "modules.py" = "https://raw.githubusercontent.com/microsoft/unilm/master/beats/modules.py"
}

function Download-File($Url, $Dest) {
    if ((Test-Path -LiteralPath $Dest) -and -not $Force) {
        Write-Host "Skipping existing file: $Dest"
        return
    }

    try {
        Write-Host "Downloading $Url"
        Invoke-WebRequest -Uri $Url -OutFile $Dest -UseBasicParsing
        Write-Host "Saved: $Dest"
    }
    catch {
        Write-Error "Failed to download $Url to $Dest. $($_.Exception.Message)"
        throw
    }
}

function Exists-Text($Path) {
    if (Test-Path -LiteralPath $Path) {
        return "yes"
    }
    return "no"
}

New-Item -ItemType Directory -Force -Path $BeatsDir | Out-Null
Write-Host "BEATs target folder: $BeatsDir"

foreach ($Name in $Sources.Keys) {
    $Dest = Join-Path $BeatsDir $Name
    Download-File $Sources[$Name] $Dest
}

$CheckpointPath = Join-Path $BeatsDir $CheckpointFileName
if ($CheckpointUrl -ne "") {
    Download-File $CheckpointUrl $CheckpointPath
}

if (-not (Test-Path -LiteralPath $CheckpointPath)) {
    Write-Warning "Checkpoint missing."
    Write-Host "Place the checkpoint manually at backend/models/beats/$CheckpointFileName"
}

Write-Host ""
Write-Host "Final BEATs setup status"
Write-Host "BEATs.py exists: $(Exists-Text (Join-Path $BeatsDir 'BEATs.py'))"
Write-Host "backbone.py exists: $(Exists-Text (Join-Path $BeatsDir 'backbone.py'))"
Write-Host "modules.py exists: $(Exists-Text (Join-Path $BeatsDir 'modules.py'))"
Write-Host "checkpoint exists: $(Exists-Text $CheckpointPath)"
