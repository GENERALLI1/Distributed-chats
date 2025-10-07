@echo off
REM Start chat client - Windows version

echo Starting Distributed Chat Client...
echo ==========================================

REM Start the client
python -m src.clients.client

echo.
echo Client stopped.
pause