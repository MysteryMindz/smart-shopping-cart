$Phone = $args -contains "-Phone"
$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

if (Test-Path ".venv\Scripts\python.exe") {
    $python = ".venv\Scripts\python.exe"
} else {
    $python = "py"
}

# Reload mode starts an extra Python process and can fail on restricted Windows
# machines. The presentation demo does not need code hot-reloading.
$bindAddress = if ($Phone) { "0.0.0.0" } else { "127.0.0.1" }
& $python -m uvicorn app.main:app --host $bindAddress --port 8000
