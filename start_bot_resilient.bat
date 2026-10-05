@echo off
title Freelance Job Discord Bot - Always-Alive Watchdog
cd /d "%~dp0"

echo =====================================================================
echo  🤖 FREELANCE JOB DISCORD BOT - ALWAYS-ALIVE WATCHDOG RUNNER
echo =====================================================================
echo  [Watchdog] This supervisor keeps your bot running 24/7.
echo  [Watchdog] Auto-reconnects when Wi-Fi drops or restores.
echo  [Watchdog] Auto-recovers if laptop sleeps, reboots, or crashes.
echo =====================================================================

:loop
echo.
echo [Watchdog] 📡 Checking internet connectivity...
:wait_net
ping -n 1 8.8.8.8 >nul 2>&1
if %errorlevel% neq 0 (
    echo [Watchdog] ⏳ Waiting for Wi-Fi / Internet connection... (Retrying in 5s)
    timeout /t 5 /nobreak >nul
    goto wait_net
)

echo [Watchdog] 🟢 Internet active. Launching Freelance Job Discord Bot...
echo.

python main.py --all

echo.
echo [Watchdog] ⚠️ Bot process stopped or disconnected.
echo [Watchdog] 🔄 Auto-restarting in 10 seconds (Press Ctrl+C to cancel)...
timeout /t 10 /nobreak >nul
goto loop
