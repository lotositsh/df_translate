@echo off
rem Double-click installer: runs install.ps1 with the execution policy bypassed for this run only, unblocks the
rem files of a downloaded archive (Mark of the Web) and keeps the window open so an error can be read.
chcp 65001 >nul
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-ChildItem -LiteralPath '%~dp0' -Recurse | Unblock-File; & '%~dp0install.ps1' %*"
echo.
pause
