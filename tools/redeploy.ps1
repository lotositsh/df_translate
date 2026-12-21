# Dev cycle: stop the game, install build\dist with dev+capture enabled, start the game, wait for the menu.
# Usage: redeploy.ps1 [-Lang ru|en] [-Wait 18]
param([string]$Lang = 'ru', [int]$Wait = 18)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$game = 'D:\steam\steamapps\common\Dwarf Fortress 975370'
& "$PSScriptRoot\game.ps1" stop
& "$root\build\dist\install.ps1" -GamePath $game | Out-Null
Set-Content -LiteralPath "$game\dfrus\config.txt" -Value "lang=$Lang", 'dev=1', 'capture=1' -Encoding ASCII
& "$PSScriptRoot\game.ps1" start
Start-Sleep -Seconds $Wait
