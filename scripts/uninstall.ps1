# Удаление русификатора Dwarf Fortress (dfrus). Возвращает файлы игры к состоянию до установки.
# Запуск: powershell -ExecutionPolicy Bypass -File uninstall.ps1 [-GamePath "D:\...\Dwarf Fortress"]
param([string]$GamePath)
. (Join-Path $PSScriptRoot 'dfrus-common.ps1')

# Скрипт может лежать в <игра>\dfrus - тогда папка игры уровнем выше.
if (-not $GamePath -and (Test-Path -LiteralPath (Join-Path $PSScriptRoot '..\Dwarf Fortress.exe'))) {
    $GamePath = Join-Path $PSScriptRoot '..'
}
$game = Find-DfrusGame $GamePath
Assert-DfrusGameClosed
# Уходим из удаляемой папки, иначе Windows не даст её удалить.
Set-Location -LiteralPath $game
if (Remove-Dfrus $game) { Write-Host 'Русификатор удалён.' }
