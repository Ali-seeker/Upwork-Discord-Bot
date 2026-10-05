@echo off
title Uninstall Bot Autostart
cd /d "%~dp0"

set "SHORTCUT_PATH=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\StartDiscordBotWatchdog.lnk"

if exist "%SHORTCUT_PATH%" (
    del "%SHORTCUT_PATH%"
    echo ✅ Autostart shortcut removed from Windows Startup folder.
) else (
    echo ℹ️ No startup shortcut found.
)

pause
