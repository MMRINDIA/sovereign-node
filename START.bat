@echo off
title SYB AI

echo Stopping old instances...
wmic process where "name='python.exe' and CommandLine like '%%sovereign_node.py%%'" call terminate >nul 2>&1
wmic process where "name='python.exe' and CommandLine like '%%master_bot.py%%'" call terminate >nul 2>&1
timeout /t 3 /nobreak >nul

cd /d "C:\Users\Monish\Downloads\sovereign-node"

REM Load secrets from .env file (never commit .env to GitHub)
if exist .env (
    for /f "usebackq tokens=1,* delims==" %%a in (".env") do (
        set "%%a=%%b"
    )
) else (
    echo ERROR: .env file not found!
    echo Copy .env.example to .env and fill in your tokens.
    pause
    exit /b 1
)
set NODE_URL=http://localhost:8899
set PYTHONIOENCODING=utf-8

echo Starting SYB AI Node...
start "SYB Node" python -u sovereign_node.py
timeout /t 8 /nobreak >nul

echo Starting Telegram Bot...
start "SYB Bot" python -u master_bot.py

echo.
echo SYB AI is running!
echo Node: http://localhost:8899
echo Bot: @Sybaiindiabot
echo.
echo Do NOT close this window.
pause
