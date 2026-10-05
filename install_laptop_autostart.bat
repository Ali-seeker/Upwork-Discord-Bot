@echo off
title Install Bot Autostart on Windows Boot
cd /d "%~dp0"

echo =====================================================================
echo  ⚙️ INSTALL BOT AUTO-START ON LAPTOP BOOT / RESTART
echo =====================================================================
echo.
echo This script will add an auto-start shortcut to your Windows Startup folder.
echo When your laptop turns on or reboots, the bot will launch automatically!
echo.

set "TARGET_BAT=%~dp0start_bot_resilient.bat"
set "SHORTCUT_PATH=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\StartDiscordBotWatchdog.lnk"

echo Creating shortcut in:
echo %SHORTCUT_PATH%
echo.

powershell -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%SHORTCUT_PATH%'); $s.TargetPath = '%TARGET_BAT%'; $s.WorkingDirectory = '%~dp0'; $s.Save()"

if exist "%SHORTCUT_PATH%" (
    echo =====================================================================
    echo  ✅ SUCCESS! Auto-start installed successfully.
    echo  Whenever you turn on or restart your laptop, the bot will start!
    echo =====================================================================
) else (
    echo ❌ Failed to create startup shortcut. You can manually copy start_bot_resilient.bat to shell:startup
)

echo.
pause
