@echo off
title StockWise Dev Server
echo ==============================================
echo   Starting StockWise Shop Management System...
echo ==============================================
echo.
echo Checking for Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in your system PATH.
    echo Please install Python and try again.
    pause
    exit /b
)

echo Python found! Starting Flask server on http://localhost:5000/
echo Press Ctrl+C in this terminal window to stop the server.
echo.
python run.py
pause
