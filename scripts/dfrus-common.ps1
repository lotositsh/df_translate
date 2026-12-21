# Общие функции установки и удаления русификатора Dwarf Fortress (dfrus).
$ErrorActionPreference = 'Stop'
$DfrusManifestName = 'install-manifest.json'

function Find-DfrusGame([string]$GamePath) {
    if (-not $GamePath) {
        # Ищем игру через библиотеки Steam.
        $steam = (Get-ItemProperty -Path 'HKCU:\Software\Valve\Steam' -ErrorAction SilentlyContinue).SteamPath
        $libs = @()
        if ($steam) {
            $libs += $steam
            $vdf = Join-Path $steam 'steamapps\libraryfolders.vdf'
            if (Test-Path -LiteralPath $vdf) {
                $libs += [regex]::Matches((Get-Content -LiteralPath $vdf -Raw), '"path"\s+"([^"]+)"') |
                    ForEach-Object { $_.Groups[1].Value -replace '\\\\', '\' }
            }
        }
        # Папка русификатора, если её распаковали прямо в папку игры (или во вложенную папку), затем
        # любая папка библиотек Steam с Dwarf Fortress.exe: имя папки игры бывает другим ("Dwarf Fortress 975370").
        $parent = Split-Path -Parent $PSScriptRoot
        $candidates = @($PSScriptRoot, $parent)
        # распаковали в свою папку рядом с игрой (steamapps\common\<папка>): соседние папки
        $candidates += Get-ChildItem -LiteralPath $parent -Directory -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName }
        foreach ($lib in $libs) {
            $common = Join-Path $lib 'steamapps\common'
            $candidates += Join-Path $common 'Dwarf Fortress'
            if (Test-Path -LiteralPath $common) {
                $candidates += Get-ChildItem -LiteralPath $common -Directory -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName }
            }
        }
        foreach ($candidate in $candidates) {
            if ($candidate -and (Test-Path -LiteralPath (Join-Path $candidate 'Dwarf Fortress.exe'))) { $GamePath = $candidate; break }
        }
    }
    if (-not $GamePath -or -not (Test-Path -LiteralPath (Join-Path $GamePath 'Dwarf Fortress.exe'))) {
        # Не нашли сами: спрашиваем (в окне install.cmd можно вставить путь из проводника).
        $answer = Read-Host 'Не найдена папка игры. Вставьте путь к папке с Dwarf Fortress.exe и нажмите Enter'
        if ($answer) { $GamePath = $answer.Trim().Trim('"') }
    }
    if (-not $GamePath -or -not (Test-Path -LiteralPath (Join-Path $GamePath 'Dwarf Fortress.exe'))) {
        throw 'Не найдена папка игры. Укажите её: -GamePath "D:\...\Dwarf Fortress"'
    }
    (Resolve-Path -LiteralPath $GamePath).Path
}

function Assert-DfrusGameClosed {
    if (Get-Process -Name 'Dwarf Fortress' -ErrorAction SilentlyContinue) {
        throw 'Dwarf Fortress запущена. Закройте игру и повторите.'
    }
}

function Get-DfrusHash([string]$Path) {
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash
}

# Возвращает игру к состоянию до установки. Файлы, изменённые после установки (Steam, DFHack), не трогает.
function Remove-Dfrus([string]$Game) {
    $dataDir = Join-Path $Game 'dfrus'
    $manifestPath = Join-Path $dataDir $DfrusManifestName
    if (-not (Test-Path -LiteralPath $manifestPath)) {
        Write-Host 'Русификатор не установлен (нет манифеста установки).'
        return $false
    }
    $manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
    $files = @($manifest.files)
    [array]::Reverse($files)
    $keptBackups = @()
    foreach ($f in $files) {
        $path = Join-Path $Game $f.path
        if (-not (Test-Path -LiteralPath $path)) {
            Write-Host "Уже отсутствует: $($f.path)"
        }
        elseif ((Get-DfrusHash $path) -ne $f.sha256) {
            Write-Warning "Файл изменён после установки и оставлен как есть: $($f.path)"
            if ($f.backup) { $keptBackups += $f.backup }
            continue
        }
        elseif ($f.path -eq 'dfhooks.dll' -and
                (Get-ChildItem -LiteralPath $Game -File | Where-Object { $_.Name -match '^dfhooks_.+\.(dll|ini)$' -and $_.Name -ne 'dfhooks_dfrus.dll' })) {
            Write-Warning 'dfhooks.dll оставлен: им пользуются другие модули (например, DFHack).'
            continue
        }
        else {
            Remove-Item -LiteralPath $path -Force
        }
        if ($f.backup -and -not (Test-Path -LiteralPath $path)) {
            Move-Item -LiteralPath (Join-Path $Game $f.backup) -Destination $path
            Write-Host "Восстановлен исходный файл: $($f.path)"
        }
    }
    if ($keptBackups.Count -gt 0) {
        $leftover = Join-Path $Game 'dfrus-backup'
        New-Item -ItemType Directory -Force -Path $leftover | Out-Null
        foreach ($b in $keptBackups) { Move-Item -LiteralPath (Join-Path $Game $b) -Destination $leftover -Force }
        Write-Warning "Резервные копии невосстановленных файлов сохранены в: $leftover"
    }
    Remove-Item -LiteralPath $dataDir -Recurse -Force
    return $true
}
