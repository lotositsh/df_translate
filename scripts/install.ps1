# Установка русификатора Dwarf Fortress (dfrus).
# Запуск: powershell -ExecutionPolicy Bypass -File install.ps1 [-GamePath "D:\...\Dwarf Fortress"]
param([string]$GamePath)
. (Join-Path $PSScriptRoot 'dfrus-common.ps1')

$game = Find-DfrusGame $GamePath
Assert-DfrusGameClosed
Write-Host "Папка игры: $game"

# Русификатор распакован прямо в папку игры: свои файлы сначала копируем во временную папку, иначе установка
# удалила бы файл, который сама же копирует.
$src = $PSScriptRoot
if ((Resolve-Path -LiteralPath $src).Path.TrimEnd('\') -eq $game.TrimEnd('\')) {
    $src = Join-Path $env:TEMP 'dfrus-install'
    if (Test-Path -LiteralPath $src) { Remove-Item -LiteralPath $src -Recurse -Force }
    New-Item -ItemType Directory -Path $src | Out-Null
    foreach ($item in 'dfhooks_dfrus.dll', 'redist', 'dfrus', 'install.ps1', 'uninstall.ps1', 'dfrus-common.ps1') {
        Copy-Item -LiteralPath (Join-Path $PSScriptRoot $item) -Destination $src -Recurse -Force
    }
}

# Повторная установка: сначала возвращаем состояние до первой установки, выбранный язык сохраняем.
$configPath = Join-Path $game 'dfrus\config.txt'
$oldConfig = $null
if (Test-Path -LiteralPath $configPath) { $oldConfig = Get-Content -LiteralPath $configPath -Raw }
if (Test-Path -LiteralPath (Join-Path $game "dfrus\$DfrusManifestName")) { Remove-Dfrus $game | Out-Null }

$entries = @()
$dataDir = Join-Path $game 'dfrus'
# Манифест пишется после каждого файла: если установка оборвётся, удаление всё равно вернёт сохранённые чужие файлы.
function Save-DfrusManifest {
    New-Item -ItemType Directory -Force -Path $dataDir | Out-Null
    [ordered]@{ installed = (Get-Date -Format s); files = $script:entries } | ConvertTo-Json -Depth 4 |
        Set-Content -LiteralPath (Join-Path $dataDir $DfrusManifestName) -Encoding UTF8
}
function Install-DfrusFile([string]$Source, [string]$RelPath) {
    $dest = Join-Path $game $RelPath
    $entry = [ordered]@{ path = $RelPath; sha256 = (Get-DfrusHash $Source); backup = $null }
    if ($RelPath -eq 'dfhooks_dfrus.dll' -and (Test-Path -LiteralPath $dest)) {
        # Наш собственный модуль (оставлен прошлой установкой): не чужой файл, просто заменяем.
        Remove-Item -LiteralPath $dest -Force
    }
    if (Test-Path -LiteralPath $dest) {
        # Чужой файл на нашем месте: сохраняем, чтобы вернуть при удалении.
        $entry.backup = "dfrus\backup\$($RelPath -replace '[\\/]', '__')"
        New-Item -ItemType Directory -Force -Path (Join-Path $game 'dfrus\backup') | Out-Null
        Move-Item -LiteralPath $dest -Destination (Join-Path $game $entry.backup) -Force
    }
    $script:entries += $entry
    Save-DfrusManifest   # до копирования: файла ещё нет, удаление это переносит и восстанавливает копию
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dest) | Out-Null
    Copy-Item -LiteralPath $Source -Destination $dest   # Copy-Item сохраняет дату изменения файла
}

Install-DfrusFile (Join-Path $src 'dfhooks_dfrus.dll') 'dfhooks_dfrus.dll'

# dfhooks.dll - загрузчик модулей (MIT, проект DFHack). Существующий никогда не перезаписываем:
# DFHack сам обновляет его при запуске. Ставим только если его нет.
if (Test-Path -LiteralPath (Join-Path $game 'dfhooks.dll')) {
    Write-Host 'dfhooks.dll уже есть - не трогаем.'
} else {
    Install-DfrusFile (Join-Path $src 'redist\dfhooks.dll') 'dfhooks.dll'
}

# Папка данных целиком наша; в манифест её файлы не вносим, при удалении убирается вся.
New-Item -ItemType Directory -Force -Path $dataDir | Out-Null
Copy-Item -Path (Join-Path $src 'dfrus\*') -Destination $dataDir -Recurse -Force
foreach ($s in 'uninstall.ps1', 'dfrus-common.ps1') {
    Copy-Item -LiteralPath (Join-Path $src $s) -Destination $dataDir -Force
}
if ($oldConfig) { Set-Content -LiteralPath $configPath -Value $oldConfig -NoNewline }

Save-DfrusManifest

Write-Host 'Готово. Запустите игру. Язык в игре: Ctrl+F2, перевод боевых сообщений: Ctrl+F3.'
Write-Host "Удаление: $dataDir\uninstall.ps1"
