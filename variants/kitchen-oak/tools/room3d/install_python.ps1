$ErrorActionPreference = 'Stop'
$launcherDirectory = Join-Path $env:LOCALAPPDATA 'Programs\Python\Launcher'
$userLauncher = Join-Path $launcherDirectory 'py.exe'

function Test-Runtime($executable, [string[]]$launcherOptions = @()) {
    if (-not (Test-Path -LiteralPath $executable -PathType Leaf)) { return $false }
    $ErrorActionPreference = 'Continue'
    & $executable @launcherOptions -c $env:PLANNER_PYTHON_CHECK >$null 2>$null
    return $LASTEXITCODE -eq 0
}

try {
    if (-not (Test-Runtime $userLauncher @('-3.11'))) {
        $architecture = $env:PROCESSOR_ARCHITEW6432
        if (-not $architecture) { $architecture = $env:PROCESSOR_ARCHITECTURE }
        if ($architecture -ne 'AMD64') { throw 'Automatic setup requires Windows x64.' }
        $expectedHash = '5EE42C4EEE1E6B4464BB23722F90B45303F79442DF63083F05322F1785F5FDDE'

        $options = @('/quiet', 'InstallAllUsers=0', 'Include_launcher=1', 'InstallLauncherAllUsers=0',
                     'Include_test=0', 'Include_doc=0', 'Shortcuts=0', 'AssociateFiles=0')
        $registered = Get-Item -Path 'HKCU:\Software\Python\PythonCore\3.11\InstallPath',
            'HKLM:\Software\Python\PythonCore\3.11\InstallPath' -ErrorAction SilentlyContinue |
            Where-Object {
                $python = $_.GetValue('ExecutablePath')
                if (-not $python -and $_.GetValue('')) {
                    $python = Join-Path ($_.GetValue('')) 'python.exe'
                }
                $python -and (Test-Runtime $python)
            }
        if ($registered) {
            Write-Host 'Installing the Python Launcher for the existing Python 3.11...'
            $options += 'LauncherOnly=1'
        } else {
            Write-Host 'Installing Python 3.11 and the Python Launcher for the current user...'
        }

        $installer = Join-Path ([IO.Path]::GetTempPath()) "planner-python-$([guid]::NewGuid()).exe"
        try {
            $ProgressPreference = 'SilentlyContinue'
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            Invoke-WebRequest -UseBasicParsing -Uri 'https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe' -TimeoutSec 120 -OutFile $installer
            if ((Get-FileHash -LiteralPath $installer -Algorithm SHA256).Hash -ne $expectedHash) {
                throw 'The downloaded Python installer failed its checksum.'
            }
            $process = Start-Process -FilePath $installer -ArgumentList $options -WindowStyle Hidden -Wait -PassThru
            if ($process.ExitCode -ne 0) { throw "Python setup returned exit code $($process.ExitCode)." }
        } finally {
            Remove-Item -LiteralPath $installer -Force -ErrorAction SilentlyContinue
        }
    }

    if (Test-Runtime $userLauncher @('-3.11')) {
        $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
        $pathEntries = [Environment]::ExpandEnvironmentVariables([string]$userPath) -split ';'
        if ($launcherDirectory -notin $pathEntries) {
            $newPath = (@($userPath, $launcherDirectory) -ne '' -ne $null) -join ';'
            [Environment]::SetEnvironmentVariable('Path', $newPath, 'User')
        }
    } elseif (-not (Test-Runtime (Join-Path $env:SystemRoot 'py.exe') @('-3.11'))) {
        throw 'The Python Launcher cannot start Python 3.11 after setup.'
    }
} catch {
    Write-Error $_ -ErrorAction Continue
    exit 1
}
