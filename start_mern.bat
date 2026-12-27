@echo off
REM Starts the MERN version: Python recognition service + Express server, then opens the app.
cd /d "%~dp0"
start "ASL - ML service (Python)" cmd /k ".venv\Scripts\activate && python src\ml_service.py"
start "ASL - Express server" cmd /k "cd mern\server && npm start"
timeout /t 6 /nobreak >nul
start "" http://localhost:5000
