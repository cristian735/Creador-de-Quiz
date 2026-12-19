$ErrorActionPreference = 'Stop'
$projectDirectory = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonPath = Join-Path $projectDirectory '.venv\Scripts\python.exe'
$quizUrl = 'http://127.0.0.1:5000'

if (-not (Test-Path $pythonPath)) {
    throw "No encuentro el entorno Python del proyecto: $pythonPath. Instala el entorno con py -m venv .venv y pip install -r requirements.txt."
}

$serverReady = $false
try {
    Invoke-WebRequest -Uri $quizUrl -UseBasicParsing -TimeoutSec 2 | Out-Null
    $serverReady = $true
} catch {
    Start-Process -FilePath $pythonPath -ArgumentList 'app.py' -WorkingDirectory $projectDirectory -WindowStyle Minimized
    for ($attempt = 0; $attempt -lt 40 -and -not $serverReady; $attempt++) {
        Start-Sleep -Milliseconds 500
        try {
            Invoke-WebRequest -Uri $quizUrl -UseBasicParsing -TimeoutSec 2 | Out-Null
            $serverReady = $true
        } catch {
        }
    }
}

if (-not $serverReady) {
    throw 'QuizLab no respondió en http://127.0.0.1:5000. Comprueba que las dependencias están instaladas y que el puerto 5000 está libre.'
}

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
