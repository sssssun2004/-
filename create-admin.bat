@echo off
echo ========================================
echo NeuralFlow AI Management Platform
echo ========================================
echo.

echo [1/2] Checking environment...
if not exist ".venv" (
    echo Error: Virtual environment not found!
    echo Please run: python -m venv .venv
    pause
    exit /b 1
)

echo [2/2] Creating admin user...
call .venv\Scripts\activate.bat

cd backend
python create_admin.py

echo.
echo ========================================
echo Admin user created successfully!
echo Username: admin
echo Password: admin123
echo ========================================
echo.

pause
