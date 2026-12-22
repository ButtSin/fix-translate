param(
    [ValidateSet("menu", "validate", "python-help", "install", "restore")]
    [string]$Action = "menu"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $root

function Find-Python {
    if ($env:ISAAC_RU_PYTHON -and (Test-Path -LiteralPath $env:ISAAC_RU_PYTHON)) {
        return $env:ISAAC_RU_PYTHON
    }
    foreach ($name in @("py", "python")) {
        $command = Get-Command $name -ErrorAction SilentlyContinue
        if (-not $command) {
            continue
        }
        try {
            $null = & $command.Source --version 2>&1
            if ($LASTEXITCODE -eq 0) {
                return $command.Source
            }
        }
        catch {
        }
    }
    return $null
}

function Select-GameFolder {
    Add-Type -AssemblyName System.Windows.Forms
    $dialog = New-Object System.Windows.Forms.FolderBrowserDialog
    $dialog.Description = "Выберите папку The Binding of Isaac Rebirth"
    $dialog.ShowNewFolderButton = $false
    if ($dialog.ShowDialog() -ne [System.Windows.Forms.DialogResult]::OK) {
        return $null
    }
    return $dialog.SelectedPath
}

function Show-PythonHelp {
    Write-Host "Python 3.10+ не найден." -ForegroundColor Red
    Write-Host "1. Установите Python Install Manager:"
    Write-Host "   https://www.python.org/downloads/windows/"
    Write-Host "2. В новом терминале установите интерпретатор:"
    Write-Host "   py install 3.13"
    Write-Host "Если Python уже установлен, откройте новый терминал или"
    Write-Host "перезапустите проводник/компьютер и снова запустите translator.bat."
}

if ($Action -eq "python-help") {
    Show-PythonHelp
    Read-Host "Нажмите Enter для выхода" | Out-Null
    exit 1
}

$python = Find-Python
if (-not $python) {
    Show-PythonHelp
    if ($Action -eq "menu") {
        Read-Host "Нажмите Enter для выхода" | Out-Null
    }
    exit 1
}

function Invoke-ProjectPython {
    param([string[]]$PythonArguments)
    & $python -B -X utf8 @PythonArguments | Out-Host
    return $LASTEXITCODE
}

function Wait-Return {
    if ($Action -eq "menu") {
        Read-Host "Нажмите Enter, чтобы вернуться в меню" | Out-Null
    }
}

if ($Action -eq "install" -or $Action -eq "restore") {
    $gameDir = Select-GameFolder
    if (-not $gameDir) {
        exit 1
    }
    if ($Action -eq "install") {
        $code = Invoke-ProjectPython @("tools\install_ru.py", "apply", $gameDir)
    }
    else {
        $code = Invoke-ProjectPython @("tools\install_ru.py", "restore", $gameDir)
    }
    Write-Host ""
    if ($code -eq 0) {
        if ($Action -eq "install") {
            Write-Host "Перевод установлен." -ForegroundColor Green
        }
        else {
            Write-Host "Оригинальные файлы возвращены." -ForegroundColor Green
        }
    }
    else {
        Write-Host "Операция завершилась с ошибкой." -ForegroundColor Red
    }
    Read-Host "Нажмите Enter для выхода" | Out-Null
    exit $code
}

if ($Action -eq "validate") {
    exit (Invoke-ProjectPython @("tools\validate_ru.py"))
}

while ($true) {
    Write-Host ""
    Write-Host "=== Инструменты переводчика Repentance+ ===" -ForegroundColor Cyan
    Write-Host "1 - Проверить файлы перевода"
    Write-Host "2 - Проверить перевод в игре (тестовая сборка --dev)"
    Write-Host "3 - Вернуть оригинальные файлы игры"
    Write-Host "4 - Извлечь английский оригинал для сверки"
    Write-Host "0 - Выход"
    $choice = (Read-Host "Выберите действие").Trim()

    if ($choice -eq "0") {
        break
    }
    if ($choice -eq "1") {
        $code = Invoke-ProjectPython @("tools\validate_ru.py")
        Wait-Return
        continue
    }
    if ($choice -eq "2") {
        $gameDir = Select-GameFolder
        if (-not $gameDir) {
            continue
        }
        $code = Invoke-ProjectPython @("tools\install_ru.py", "apply", "--dev", $gameDir)
        if ($code -eq 0) {
            Write-Host "Тест установлен. После проверки выберите пункт 3, чтобы вернуть оригиналы." -ForegroundColor Yellow
        }
        Wait-Return
        continue
    }
    if ($choice -eq "3") {
        $gameDir = Select-GameFolder
        if (-not $gameDir) {
            continue
        }
        $code = Invoke-ProjectPython @("tools\install_ru.py", "restore", $gameDir)
        Wait-Return
        continue
    }
    if ($choice -eq "4") {
        $backupArchive = Join-Path $root "backups\afterbirthp.a.original"
        if (Test-Path -LiteralPath $backupArchive -PathType Leaf) {
            $archivePath = $backupArchive
            Write-Host "Использую резервную копию оригинала: backups\afterbirthp.a.original" -ForegroundColor Cyan
        }
        else {
            $gameDir = Select-GameFolder
            if (-not $gameDir) {
                continue
            }
            $archivePath = Join-Path $gameDir "resources\packed\afterbirthp.a"
            if (-not (Test-Path -LiteralPath $archivePath -PathType Leaf)) {
                Write-Host "В выбранной папке не найден resources\packed\afterbirthp.a." -ForegroundColor Red
                Wait-Return
                continue
            }
        }
        $outDir = Join-Path $root "original-sources"
        $code = Invoke-ProjectPython @("tools\extract_source.py", $archivePath, $outDir)
        if ($code -eq 0) {
            Write-Host "Готово: original-sources\info_display.original.xml" -ForegroundColor Green
            Write-Host "Откройте его рядом с translation\info_display.ru.xml." -ForegroundColor Green
        }
        else {
            Write-Host "Не удалось извлечь оригинал. Если игра уже пропатчена, сначала верните оригиналы пунктом 3." -ForegroundColor Yellow
        }
        Wait-Return
        continue
    }
    Write-Host "Неизвестный пункт меню." -ForegroundColor Yellow
}
