param([string]$DataDir, [string]$ResourceDir)
$ErrorActionPreference = 'Stop'
if ([Console]::ReadLine() -ne 'start') { exit 1 }
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
# A desktop launcher may inherit the module path of PowerShell 7. Use the
# matching Windows PowerShell built-ins regardless of how the game was opened.
$env:PSModulePath = [IO.Path]::Combine($PSHOME, 'Modules')
function Step([string]$Message) { [Console]::WriteLine("STEP $Message") }

try {
    # Tauri can supply extended-length Win32 paths. Windows PowerShell 5.1
    # cannot use them with its FileSystem provider (Join-Path, Get-FileHash).
    $DataDir = $DataDir -replace '^\\\\\?\\UNC\\', '\\' -replace '^\\\\\?\\', ''
    $ResourceDir = $ResourceDir -replace '^\\\\\?\\UNC\\', '\\' -replace '^\\\\\?\\', ''
    Set-Location -LiteralPath $ResourceDir
    Step 'Checking NVIDIA graphics'
    $smi = Get-Command nvidia-smi.exe -ErrorAction SilentlyContinue
    if (!$smi) { throw 'Spoken scoring needs an NVIDIA GPU and driver. Manual play is available.' }
    & $smi.Source --query-gpu=name --format=csv,noheader
    if ($LASTEXITCODE) { throw 'The NVIDIA driver is unavailable. Update it, then retry.' }

    $runtime = Join-Path $DataDir 'runtime'
    [IO.Directory]::CreateDirectory($runtime) | Out-Null
    $env:VQB_MODELS_DIR = Join-Path $DataDir 'models'
    $env:VQB_AI_DATA = $DataDir
    $env:PYTHONUTF8 = '1'
    $env:PYTHONDONTWRITEBYTECODE = '1'
    $env:HF_HUB_DISABLE_SYMLINKS_WARNING = '1'
    $python = Join-Path $runtime 'venv\Scripts\python.exe'
    if ($env:VQB_DEV_ROOT -and (Test-Path -LiteralPath (Join-Path $env:VQB_DEV_ROOT '.venv\Scripts\python.exe'))) {
        $python = Join-Path $env:VQB_DEV_ROOT '.venv\Scripts\python.exe'
        $env:VQB_MODELS_DIR = Join-Path $env:VQB_DEV_ROOT '.models'
    } else {
        $requirements = Join-Path $ResourceDir 'api\requirements.txt'
        $stamp = Join-Path $runtime 'requirements.sha256'
        $digest = (Get-FileHash -LiteralPath $requirements).Hash
        if (!(Test-Path $python) -or !(Test-Path $stamp) -or (Get-Content $stamp -Raw).Trim() -ne $digest) {
            $uvDir = Join-Path $runtime 'uv-0.13.10'
            $uv = Join-Path $uvDir 'uv.exe'
            if (!(Test-Path -LiteralPath $uv)) {
                Step 'Downloading the Python setup tool (15 MB)'
                $zip = Join-Path $runtime 'uv-0.13.10.zip'
                & curl.exe -fLsS --retry 3 -o $zip 'https://github.com/astral-sh/uv/releases/download/0.13.10/uv-x86_64-pc-windows-msvc.zip'
                if ($LASTEXITCODE -or (Get-FileHash $zip).Hash -ne '297b3881fe1adfb922becc2c1613202abb41dc83ea5ff43d472aa087ca1f8683') {
                    throw 'Could not verify the Python setup download. Check your connection and retry.'
                }
                Expand-Archive -LiteralPath $zip -DestinationPath $uvDir -Force
            }
            $env:UV_PYTHON_INSTALL_DIR = Join-Path $runtime 'python'
            $env:UV_CACHE_DIR = Join-Path $runtime 'cache'
            $env:UV_NO_CONFIG = '1'
            if (!(Test-Path $python)) {
                Step 'Installing private Python 3.13'
                & $uv venv --python 3.13.14 --managed-python --seed (Join-Path $runtime 'venv')
                if ($LASTEXITCODE) { throw 'Python setup failed. Check your connection and free space, then retry.' }
            }
            Step 'Installing speech and GPU libraries'
            & $uv pip install --python $python -r $requirements
            if ($LASTEXITCODE) { throw 'Speech library setup failed. Check ai-setup.log, then retry.' }
            [IO.File]::WriteAllText($stamp, $digest)
        }
    }
    & $python -m api.desktop_service
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
} catch {
    [Console]::Error.WriteLine($_.Exception.ToString())
    [Console]::Error.WriteLine($_.ScriptStackTrace)
    [Console]::WriteLine("ERROR " + $_.Exception.Message)
    exit 1
}
