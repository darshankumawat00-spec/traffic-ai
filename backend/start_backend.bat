@echo off
setlocal
cd /d "%~dp0"
if errorlevel 1 (
    echo Could not open the backend folder.
    pause
    exit /b 1
)

echo Starting the Traffic AI backend at http://127.0.0.1:8000
echo Keep this window open while using the app. Press Ctrl+C to stop the server.
echo.

python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
if errorlevel 1 (
    echo.
    echo The backend stopped with an error. Check the message above.
    pause
)
