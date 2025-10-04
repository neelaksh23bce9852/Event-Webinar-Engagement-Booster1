@echo off
echo Starting Event Engagement System for Public Access...
echo.
echo This will start both the Flask server and CloudFlare tunnel
echo Keep this window open to maintain public access!
echo.

cd /d "n:\Downloads\event_engagement_booster"

echo Activating virtual environment...
call venv\Scripts\activate.bat

echo Starting Flask server in background...
start "Flask Server" cmd /k "python server.py"

echo Waiting 5 seconds for server to start...
timeout /t 5 /nobreak >nul

echo Starting CloudFlare tunnel...
echo Your public link will appear below:
echo.
npx cloudflared tunnel --url http://localhost:5000

pause