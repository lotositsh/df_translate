# Dev test driver for the real game. Usage:
#   game.ps1 start            launch the game and wait for its window
#   game.ps1 shot <out.png> ["<dev command>" ...]   capture the game window only (refuses if it is not in the
#                             foreground); optional dev commands run 0.9 s before the capture
#   game.ps1 click <x> <y>    left click at client pixel x,y (dev harness; no focus needed)
#   game.ps1 pshot <out.png>  capture the window through PrintWindow (works in the background)
#   game.ps1 cmd "<line>" ... queue dev-harness commands (dfrus\cmd.txt): "dump screen.txt", "key 40000042 40"
#   game.ps1 stop             close the game without saving
param([Parameter(Mandatory)][string]$Action, [Parameter(ValueFromRemainingArguments)][string[]]$Rest)
$ErrorActionPreference = 'Stop'
$game = 'D:\steam\steamapps\common\Dwarf Fortress 975370'

Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @'
using System; using System.Runtime.InteropServices;
public static class DfWin {
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern void mouse_event(uint flags, uint dx, uint dy, uint data, UIntPtr extra);
    [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint msg, IntPtr w, IntPtr l);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint flags);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
}
'@
[DfWin]::SetProcessDPIAware() | Out-Null

function Get-Game { Get-Process -Name 'Dwarf Fortress' -ErrorAction SilentlyContinue | Select-Object -First 1 }

switch ($Action) {
    'start' {
        if (Get-Game) { 'already running'; break }
        Start-Process -FilePath (Join-Path $game 'Dwarf Fortress.exe') -WorkingDirectory $game
        foreach ($i in 1..60) {
            Start-Sleep -Milliseconds 500
            $p = Get-Game
            if ($p -and $p.MainWindowHandle -ne 0) { "window up after $($i * 0.5)s, pid $($p.Id)"; break }
        }
        if (-not (Get-Game)) { throw 'game did not start' }
    }
    'shot' {
        $p = Get-Game
        if (-not $p) { throw 'game is not running' }
        [DfWin]::SetForegroundWindow($p.MainWindowHandle) | Out-Null
        # optional extra arguments: dev commands to run just before the capture
        if ($Rest.Count -gt 1) { Set-Content -LiteralPath (Join-Path $game 'dfrus\cmd.txt') -Value $Rest[1..($Rest.Count - 1)] -Encoding ASCII }
        Start-Sleep -Milliseconds 900
        if ([DfWin]::GetForegroundWindow() -ne $p.MainWindowHandle) { throw 'game window is not in the foreground; not capturing other windows' }
        $r = New-Object DfWin+RECT
        [DfWin]::GetWindowRect($p.MainWindowHandle, [ref]$r) | Out-Null
        $w = $r.R - $r.L; $h = $r.B - $r.T
        $bmp = New-Object System.Drawing.Bitmap $w, $h
        $g = [System.Drawing.Graphics]::FromImage($bmp)
        $g.CopyFromScreen($r.L, $r.T, 0, 0, $bmp.Size)
        $bmp.Save($Rest[0], [System.Drawing.Imaging.ImageFormat]::Png)
        "saved $($Rest[0]) ${w}x${h}"
    }
    'click' {
        # left click at client pixel x y through the dev harness (dfrus\cmd.txt): needs no focus, leaves the real pointer alone
        Set-Content -LiteralPath (Join-Path $game 'dfrus\cmd.txt') -Value "click $($Rest[0]) $($Rest[1])" -Encoding ASCII
        Start-Sleep -Milliseconds 1800
        "clicked $($Rest[0]),$($Rest[1])"
    }
    'pshot' {
        # capture the game window through PrintWindow: works while the window is behind others
        $p = Get-Game
        if (-not $p) { throw 'game is not running' }
        $r = New-Object DfWin+RECT
        [DfWin]::GetClientRect($p.MainWindowHandle, [ref]$r) | Out-Null
        $bmp = New-Object System.Drawing.Bitmap $r.R, $r.B
        $g = [System.Drawing.Graphics]::FromImage($bmp)
        $dc = $g.GetHdc(); [DfWin]::PrintWindow($p.MainWindowHandle, $dc, 3) | Out-Null; $g.ReleaseHdc($dc)
        $bmp.Save((Join-Path (Get-Location) $Rest[0]), [System.Drawing.Imaging.ImageFormat]::Png)
        "saved $($Rest[0]) $($r.R)x$($r.B)"
    }
    'cmd' {
        Set-Content -LiteralPath (Join-Path $game 'dfrus\cmd.txt') -Value $Rest -Encoding ASCII
        Start-Sleep -Milliseconds 1200
    }
    'stop' {
        $p = Get-Game
        if ($p) { $p | Stop-Process -Force; $p.WaitForExit(15000) | Out-Null; 'stopped' } else { 'not running' }
    }
    default { throw "unknown action $Action" }
}
