@echo off
echo ============================================
echo   SOVEREIGN AI — STARTING EVERYTHING
echo ============================================
echo.

set TELEGRAM_TOKEN=YOUR_BOT_TOKEN_HERE
set STORAGE_CHANNEL=YOUR_CHANNEL_ID_HERE
set REPO=MMRINDIA/sovereign-node
set NODE_URL=http://localhost:8899
set AIDEN_URL=http://localhost:8800

echo [1/3] Starting AI Node (port 8899)...
start "Sovereign Node" python sovereign_node.py

timeout /t 5 /nobreak >nul

echo [2/3] Starting Telegram Bot...
start "Master Bot" python master_bot.py

echo [3/3] Building Knowledge Base (first time only)...
start "Knowledge Setup" python telegram_storage.py

echo.
echo ============================================
echo   ALL SYSTEMS RUNNING
echo   AI Node:  http://localhost:8899
echo   Telegram: Check your bot
echo ============================================
pause
