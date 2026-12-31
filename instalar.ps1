<#
Instala o Jarvis: ambiente Python próprio, Ollama, modelo de linguagem e modelos de voz.
Não precisa de compilador nem de administrador. Pode ser executado de novo: o que já está pronto é pulado.

  .\instalar.ps1                  instala
  .\instalar.ps1 -Verificar       só mostra o que falta e o espaço usado, sem mudar nada
  .\instalar.ps1 -TodasAsVozes    baixa também as vozes do Piper (cerca de 250 MB)
  .\instalar.ps1 -EnxugarOllama   apaga do Ollama as bibliotecas de placas de vídeo que este computador não tem
#>
param([switch]$Verificar, [switch]$TodasAsVozes, [switch]$EnxugarOllama)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$aqui = $PSScriptRoot
$dados = Join-Path $env:LOCALAPPDATA 'AssistenteVoz'
$ambiente = Join-Path $dados 'ambiente'
$py = Join-Path $ambiente 'Scripts\python.exe'
$modelo = 'qwen3.5:4b'
# A mesma regra de jarvis/preferencias.py
$pasta = if ($env:JARVIS_MODELOS) { $env:JARVIS_MODELOS } elseif (Test-Path 'E:\OpenJarvis') { 'E:\OpenJarvis' } elseif (Test-Path 'D:\OpenJarvis') { 'D:\OpenJarvis' } else { Join-Path $dados 'modelos' }
# O que já está na pasta de dados, que costuma ser o SSD, vale antes do que está em $pasta
function Get-PastaModelo([string]$nome) {
    $noSsd = Join-Path $dados "modelos\$nome"
    if (-not $env:JARVIS_MODELOS -and (Test-Path $noSsd)) { return $noSsd }
    return Join-Path $pasta $nome
}
$falta = New-Object System.Collections.Generic.List[string]

function Show-Passo([string]$nome, [bool]$pronto) {
    if ($pronto) { Write-Host "[ok]    $nome" -ForegroundColor Green }
    else { Write-Host "[falta] $nome" -ForegroundColor Yellow; $falta.Add($nome) }
}
function Update-Caminho {
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User') + ";$env:USERPROFILE\.local\bin;$env:LOCALAPPDATA\Programs\Ollama;$env:LOCALAPPDATA\Microsoft\WinGet\Links"
}
function Test-Programa([string]$nome) { return [bool](Get-Command $nome -ErrorAction SilentlyContinue) }
function Invoke-Programa([string]$oque, [scriptblock]$comando) {
    Write-Host "`n==> $oque" -ForegroundColor Cyan
    & $comando
    if ($LASTEXITCODE -ne 0) { throw "Falhou: $oque (código $LASTEXITCODE). Corrija e rode de novo; o que já foi feito será pulado." }
}
function Install-Pacote([string]$nome, [string]$id) {
    if (-not (Test-Programa 'winget')) { throw "Instale o $nome pelo site oficial e rode este instalador de novo (o winget não está disponível)." }
    Invoke-Programa $nome { winget install --exact --id $id --scope user --accept-source-agreements --accept-package-agreements --disable-interactivity }
    Update-Caminho
}
function Test-Bibliotecas {
    if (-not (Test-Path $py)) { return $false }
    & $py -c "import importlib.util as u, sys; sys.exit(any(u.find_spec(m) is None for m in ('sounddevice','onnxruntime','misaki','ddgs','pdfplumber','docx','psutil','PySide6','winrt.windows.media.control','winrt.windows.ui.notifications.management','uiautomation')))"
    return $LASTEXITCODE -eq 0
}
function Test-Ollama { try { return [bool](Invoke-RestMethod 'http://127.0.0.1:11434/api/version' -TimeoutSec 5) } catch { return $false } }
function Start-Ollama {
    if (Test-Ollama) { return }
    $app = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama app.exe'
    if (Test-Path $app) { Start-Process $app }
    foreach ($i in 1..60) { if (Test-Ollama) { return }; Start-Sleep 1 }
    throw 'O Ollama não abriu. Abra-o pelo menu Iniciar e rode este instalador de novo.'
}
function Test-Modelo {
    try { $lista = (Invoke-RestMethod 'http://127.0.0.1:11434/api/tags' -TimeoutSec 5).models } catch { return $false }
    return [bool]($lista | Where-Object { $_.name -eq $modelo })
}
function Test-Modelos {
    foreach ($a in 'wakeword\hey_jarvis_v0.1.onnx', 'wakeword\embedding_model.onnx', 'wakeword\melspectrogram.onnx', 'kokoro\model.onnx', 'kokoro\tokenizer.json', 'kokoro\pm_santa.bin', 'parakeet\encoder-model.int8.onnx', 'parakeet\decoder_joint-model.int8.onnx', 'parakeet\nemo128.onnx', 'parakeet\vocab.txt') {
        if (-not (Test-Path (Join-Path (Get-PastaModelo (Split-Path $a)) (Split-Path $a -Leaf)))) { return $false }
    }
    return $true
}
function Get-Tamanho([string]$caminho) {
    if (-not (Test-Path $caminho)) { return 0 }
    return (Get-ChildItem $caminho -Recurse -File -Force -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum / 1GB
}
# Bibliotecas de placa de vídeo do Ollama que não servem para as placas deste computador.
function Get-SobraOllama {
    $placas = (Get-CimInstance Win32_VideoController).Name -join ' '
    $nvidia, $amd = ($placas -match 'NVIDIA'), ($placas -match 'AMD|Radeon')
    # O ROCm só atende placas AMD recentes; as RX 400 e 500 usam Vulkan.
    $rocm = $amd -and $placas -notmatch 'RX (4|5)[0-9]0\b'
    Get-ChildItem (Join-Path $env:LOCALAPPDATA 'Programs\Ollama\lib\ollama') -Directory -ErrorAction SilentlyContinue |
        Where-Object { ($_.Name -like 'cuda*' -and -not $nvidia) -or ($_.Name -like 'rocm*' -and -not $rocm) }
}

Update-Caminho
$estado = [ordered]@{
    'uv (monta o ambiente Python)'  = Test-Programa 'uv'
    'Bibliotecas do Jarvis'         = Test-Bibliotecas
    'Ollama'                        = Test-Programa 'ollama'
    "Modelo $modelo"                = Test-Modelo
    'Modelos de voz e "Hey Jarvis"' = Test-Modelos
}
foreach ($item in $estado.GetEnumerator()) { Show-Passo $item.Key $item.Value }
$sobra = @(Get-SobraOllama)
$gbSobra = ($sobra | ForEach-Object { Get-Tamanho $_.FullName } | Measure-Object -Sum).Sum

if ($EnxugarOllama) {
    if (-not $sobra.Count) { Write-Host "`nNada a enxugar no Ollama."; exit 0 }
    Write-Host ("`nEstas pastas do Ollama não servem para a sua placa de vídeo ({0:N1} GB):" -f $gbSobra)
    $sobra | ForEach-Object { Write-Host "  $($_.FullName)" }
    Write-Host 'Uma atualização do Ollama traz essas pastas de volta. Feche o Jarvis e o Ollama antes de continuar.'
    if ((Read-Host 'Apagar? (s/n)') -notmatch '^[sS]') { exit 1 }
    $sobra | Remove-Item -Recurse -Force
    Write-Host 'Pronto.' -ForegroundColor Green
    exit 0
}
if ($Verificar) {
    $oll = if ($env:OLLAMA_MODELS) { $env:OLLAMA_MODELS } else { Join-Path $env:USERPROFILE '.ollama\models' }
    Write-Host "`nEspaço usado:"
    foreach ($p in @(@('Bibliotecas', $ambiente), @('Modelo de linguagem', $oll), @('Voz: ouvir', (Get-PastaModelo 'parakeet')),
                     @('Voz: falar', (Get-PastaModelo 'kokoro')), @('Vozes extras', (Get-PastaModelo 'piper')), @('Programa Ollama', "$env:LOCALAPPDATA\Programs\Ollama"))) {
        Write-Host ("  {0,5:N1} GB  {1}" -f (Get-Tamanho $p[1]), $p[0])
    }
    if ($gbSobra -gt 0.1) { Write-Host ("  Do Ollama, {0:N1} GB são de placas que você não tem: .\Instalar.cmd -EnxugarOllama" -f $gbSobra) }
    if ($falta.Count) { exit 1 } else { exit 0 }
}

if ($falta.Count) {
    $livre = (Get-PSDrive ($env:LOCALAPPDATA.Substring(0, 1))).Free / 1GB
    $precisa = 0.7
    if (-not $estado['Ollama']) { $precisa += 4 }
    if (-not $estado["Modelo $modelo"] -and -not $env:OLLAMA_MODELS) { $precisa += 3.4 }
    if (-not $estado['Modelos de voz e "Hey Jarvis"'] -and $pasta.StartsWith($env:LOCALAPPDATA)) { $precisa += 1.1 }
    if ($livre -lt $precisa + 1) { Write-Warning ("Há {0:N1} GB livres neste disco e a instalação precisa de uns {1:N1} GB." -f $livre, $precisa) }
    Write-Host "`nVou baixar e instalar o que falta: $($falta -join ', ')."
    if ((Read-Host 'Continuar? (s/n)') -notmatch '^[sS]') { exit 1 }
}
if (-not $estado['uv (monta o ambiente Python)']) { Install-Pacote 'uv' 'astral-sh.uv' }
if (-not $estado['Bibliotecas do Jarvis']) {
    if (-not (Test-Path $py)) { Invoke-Programa 'Ambiente Python' { uv venv --python 3.13 $ambiente } }
    # O arquivo lock traz as versões testadas e o resumo de cada uma: pacote trocado não instala.
    Invoke-Programa 'Bibliotecas (600 MB)' { uv pip install --python $py --compile-bytecode --require-hashes -r (Join-Path $aqui 'requirements.lock') }
}
if (-not $estado['Ollama']) { Install-Pacote 'Ollama' 'Ollama.Ollama' }
Start-Ollama
if (-not (Test-Modelo)) { Invoke-Programa "Modelo $modelo (3,3 GB)" { ollama pull $modelo } }
if ($TodasAsVozes -or -not (Test-Modelos)) {
    $extras = @(); if ($TodasAsVozes) { $extras += '--todas-as-vozes' }
    Invoke-Programa 'Modelos de voz (1 GB)' { & $py (Join-Path $aqui 'jarvis\baixar_modelos.py') @extras }
}
Invoke-Programa 'Jarvis.exe e atalho' { & $py (Join-Path $aqui 'jarvis\atalhos.py') }
if ($gbSobra -gt 0.1) { Write-Host ("`nDica: {0:N1} GB do Ollama são de placas de vídeo que você não tem. Para apagar: .\Instalar.cmd -EnxugarOllama" -f $gbSobra) }
Write-Host "`nPronto! Abra o Jarvis pelo atalho da Área de Trabalho." -ForegroundColor Green
