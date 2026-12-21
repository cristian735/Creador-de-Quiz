param([switch]$SinNavegador)
$ErrorActionPreference = 'Stop'
$projectDirectory = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonPath = Join-Path $projectDirectory '.venv\Scripts\python.exe'
$quizUrl = 'http://127.0.0.1:5000'

if (-not (Test-Path $pythonPath)) {
    throw "No encuentro el entorno Python del proyecto: $pythonPath. Instala el entorno con py -m venv .venv y pip install -r requirements.txt."
}

function Get-QuizRuntime {
    try {
        return Invoke-RestMethod -Uri "$quizUrl/api/runtime" -TimeoutSec 3
    } catch { return $null }
}

$runtime = Get-QuizRuntime
$serverReady = $runtime.app -eq 'QuizLab' -and $runtime.design -eq 'Pop'
if ($serverReady) {
    $listener = Get-NetTCPConnection -LocalPort 5000 -State Listen | Select-Object -First 1
    $server = Get-CimInstance Win32_Process -Filter "ProcessId=$($listener.OwningProcess)"
    $latest = Get-ChildItem -LiteralPath $projectDirectory -File -Filter '*.py' |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($latest.LastWriteTime -gt $server.CreationDate) {
        if ($server.CommandLine.Trim() -ne ('"' + $pythonPath + '" app.py')) {
            throw 'El servidor no pertenece a esta carpeta. No se ha detenido.'
        }
        $runtime = Get-QuizRuntime
        if ($runtime.app -ne 'QuizLab' -or $runtime.busy) {
            throw 'QuizLab ocupado. Vuelve a abrirlo cuando termine el trabajo.'
        }
        $process = Get-Process -Id $server.ProcessId
        if ($process.StartTime -gt $latest.LastWriteTime) { throw 'El servidor ha cambiado.' }
        Stop-Process -InputObject $process -ErrorAction Stop
        $process.WaitForExit()
        $serverReady = $false
    }
}
if (-not $serverReady) {
    Start-Process -FilePath $pythonPath -ArgumentList 'app.py' -WorkingDirectory $projectDirectory -WindowStyle Hidden
    for ($attempt = 0; $attempt -lt 40 -and -not $serverReady; $attempt++) {
        Start-Sleep -Milliseconds 500
        try {
            $runtime = Get-QuizRuntime
            $serverReady = $runtime.app -eq 'QuizLab' -and $runtime.design -eq 'Pop'
        } catch {
        }
    }
}

if (-not $serverReady) {
    throw 'QuizLab no respondió en http://127.0.0.1:5000. Comprueba que las dependencias están instaladas y que el puerto 5000 está libre.'
}

if ($SinNavegador) { return }
$chromePaths = @(
    (Join-Path $env:ProgramFiles 'Google\Chrome\Application\chrome.exe'),
    (Join-Path ${env:ProgramFiles(x86)} 'Google\Chrome\Application\chrome.exe'),
    (Join-Path $env:LOCALAPPDATA 'Google\Chrome\Application\chrome.exe')
)
$chromePath = $chromePaths | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1

if ($chromePath) {
    Start-Process -FilePath $chromePath -ArgumentList $quizUrl
} else {
    Start-Process $quizUrl
}
