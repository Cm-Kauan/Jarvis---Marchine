<#
Instala o Jarvis: OpenJarvis, voz, modelo de linguagem, interface e modelos de voz.
Pode ser executado de novo: o que já está pronto é pulado.

  .\instalar.ps1                  instala
  .\instalar.ps1 -Verificar       só mostra o que falta, sem mudar nada
  .\instalar.ps1 -TodasAsVozes    baixa também as vozes do Piper (cerca de 250 MB)
#>
param([switch]$Verificar, [switch]$TodasAsVozes)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$aqui = $PSScriptRoot
$fonte = Join-Path $env:LOCALAPPDATA 'OpenJarvis\src'
$py = Join-Path $fonte '.venv\Scripts\python.exe'
$modelo = 'qwen3.5:4b'
$falta = New-Object System.Collections.Generic.List[string]

function Show-Passo([string]$nome, [bool]$pronto) {
    if ($pronto) { Write-Host "[ok]    $nome" -ForegroundColor Green }
    else { Write-Host "[falta] $nome" -ForegroundColor Yellow; $falta.Add($nome) }
}
function Update-Caminho {
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User') + ";$env:USERPROFILE\.local\bin;$env:LOCALAPPDATA\Programs\Ollama"
}
function Test-Programa([string]$nome) { return [bool](Get-Command $nome -ErrorAction SilentlyContinue) }
function Invoke-Programa([string]$oque, [scriptblock]$comando) {
    Write-Host "`n==> $oque" -ForegroundColor Cyan
    & $comando
    if ($LASTEXITCODE -ne 0) { throw "Falhou: $oque (código $LASTEXITCODE). Corrija e rode de novo; o que já foi feito será pulado." }
}
function Test-Compilador {
    $vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
    if (-not (Test-Path $vswhere)) { return $false }
    return [bool](& $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath)
}
function Test-Voz {
    if (-not (Test-Path $py)) { return $false }
    & $py -c "import importlib.util as u, sys; sys.exit(any(u.find_spec(m) is None for m in ('kokoro','faster_whisper','sounddevice','onnxruntime','ddgs','pdfplumber','docx','psutil')))"
    return $LASTEXITCODE -eq 0
}
function Test-Modelo {
    if (-not (Test-Programa 'ollama')) { return $false }
    try { $lista = (Invoke-RestMethod 'http://127.0.0.1:11434/api/tags' -TimeoutSec 5).models } catch { return $false }
    return [bool]($lista | Where-Object { $_.name -eq $modelo })
}
function Test-Modelos {
    if (-not (Test-Path $py)) { return $false }
    $pasta = & $py -c "import sys; sys.path.insert(0, sys.argv[1]); import preferencias; print(preferencias.pasta_modelos())" (Join-Path $aqui 'jarvis')
    return (Test-Path "$pasta\wakeword\hey_jarvis_v0.1.onnx") -and (Test-Path "$pasta\huggingface\hub\models--hexgrad--Kokoro-82M") -and (Test-Path "$pasta\huggingface\hub\models--Systran--faster-whisper-small")
}

Update-Caminho
$config = Join-Path $env:USERPROFILE '.openjarvis\config.toml'
$estado = [ordered]@{
    'Compilador C++ (Build Tools)'  = Test-Compilador
    'OpenJarvis'                    = Test-Path $py
    'Bibliotecas de voz'            = Test-Voz
    "Modelo $modelo no Ollama"      = Test-Modelo
    'Configuração do OpenJarvis'    = Test-Path $config
    'Interface (PySide6)'           = Test-Path (Join-Path $aqui 'libs\PySide6\QtWidgets.pyd')
    'Modelos de voz e "Hey Jarvis"' = Test-Modelos
}
foreach ($item in $estado.GetEnumerator()) { Show-Passo $item.Key $item.Value }
if ($Verificar) { if ($falta.Count) { exit 1 } else { exit 0 } }

if ($falta.Count) {
    $livre = (Get-PSDrive ($env:LOCALAPPDATA.Substring(0, 1))).Free / 1GB
    if ($livre -lt 20) { Write-Warning ("Há {0:N0} GB livres; a instalação completa pede cerca de 20 GB." -f $livre) }
}
# O compilador só é preciso para montar o OpenJarvis.
if (-not $estado['OpenJarvis'] -and -not $estado['Compilador C++ (Build Tools)']) {
    Write-Host "`nInstale antes o compilador C++ e rode este instalador de novo:"
    Write-Host '  winget install Microsoft.VisualStudio.2022.BuildTools --override "--wait --passive --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"'
    exit 1
}
if (-not $estado['OpenJarvis']) {
    Write-Host "`nO próximo passo baixa e executa o instalador oficial do OpenJarvis (open-jarvis.github.io)."
    if ((Read-Host 'Continuar? (s/n)') -notmatch '^[sS]') { exit 1 }
    $oficial = Join-Path $env:TEMP 'openjarvis-install.ps1'
    Invoke-WebRequest -UseBasicParsing 'https://open-jarvis.github.io/OpenJarvis/install.ps1' -OutFile $oficial
    Invoke-Programa 'OpenJarvis' { powershell -NoProfile -ExecutionPolicy Bypass -File $oficial }
    Update-Caminho
    if (-not (Test-Path $py)) { throw "O OpenJarvis não apareceu em $fonte. Veja as mensagens acima." }
}
if (-not (Test-Voz)) {
    Push-Location $fonte
    try { Invoke-Programa 'Bibliotecas de voz' { uv sync --extra desktop --extra voice --group desktop-native } } finally { Pop-Location }
}
if (-not (Test-Modelo)) { Invoke-Programa "Modelo $modelo (3,3 GB)" { ollama pull $modelo } }
if (-not (Test-Path $config)) {
    New-Item -ItemType Directory -Force (Split-Path $config) | Out-Null
    Copy-Item (Join-Path $aqui 'config.exemplo.toml') $config
} else {
    Write-Host "`nMantive a sua configuração em $config. Compare com config.exemplo.toml se a voz não carregar."
}
if (-not $estado['Interface (PySide6)']) {
    Invoke-Programa 'Interface' { uv pip install --python $py --target (Join-Path $aqui 'libs') --no-deps -r (Join-Path $aqui 'requirements.txt') }
}
if ($TodasAsVozes -or -not (Test-Modelos)) {
    $extras = @(); if ($TodasAsVozes) { $extras += '--todas-as-vozes' }
    Invoke-Programa 'Modelos de voz' { & $py (Join-Path $aqui 'jarvis\baixar_modelos.py') @extras }
}
Invoke-Programa 'Jarvis.exe e atalho' { & $py (Join-Path $aqui 'jarvis\atalhos.py') }
Write-Host "`nPronto! Abra o Jarvis pelo atalho da Área de Trabalho." -ForegroundColor Green
