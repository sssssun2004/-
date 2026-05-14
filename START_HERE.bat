@echo off
chcp 65001 >nul
color 0A
cls
echo.
echo ========================================
echo    NeuralFlow AI Platform Launcher
echo ========================================
echo.
echo [INFO] Starting services...
echo.

REM 检查虚拟环境
if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment not found!
    echo Please run: python -m venv .venv
    echo Then run: .venv\Scripts\pip install -r backend\requirements.txt
    pause
    exit /b 1
)

REM 启动后端
echo [1/2] Starting backend server...
start "NeuralFlow Backend" cmd /k "cd /d %~dp0 && .venv\Scripts\python.exe -m backend.app.main"
timeout /t 3 /nobreak >nul

REM 启动前端
echo [2/2] Starting frontend server...
start "NeuralFlow Frontend" cmd /k "cd /d %~dp0frontend && python -m http.server 8080"
timeout /t 2 /nobreak >nul

echo.
echo ========================================
echo    Services Started Successfully!
echo ========================================
echo.
echo Backend API: http://localhost:8000
echo Frontend UI: http://localhost:8080
echo API Docs:    http://localhost:8000/docs
echo.
echo Login credentials:
echo   Username: admin
echo   Password: admin123
echo.
echo [TIP] Two windows will open for backend and frontend
echo [TIP] Press Ctrl+C in each window to stop services
echo.
echo Opening browser in 3 seconds...
timeout /t 3 /nobreak >nul

REM 打开浏览器
start http://localhost:8080

echo.
echo [INFO] Browser opened. Enjoy using NeuralFlow!
echo [INFO] You can close this window now.
echo.
pause
