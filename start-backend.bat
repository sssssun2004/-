@echo off
echo ========================================
echo NeuralFlow AI Management Platform
echo ========================================
echo.

echo [1/3] Checking environment...
if not exist ".venv" (
    echo Error: Virtual environment not found!
    echo Please create venv first: python -m venv .venv
    pause
    exit /b 1
)

echo [2/3] Activating virtual environment...
call .venv\Scripts\activate.bat

echo [3/3] Starting backend server...
echo.
echo Backend API will run on: http://localhost:8000
echo API Documentation: http://localhost:8000/docs
echo.
echo To stop the server, press Ctrl+C
echo.

cd backend
python -m app.main

pause
