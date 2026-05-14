@echo off
echo ========================================
echo NeuralFlow AI Management Platform
echo Frontend Server
echo ========================================
echo.

echo Starting frontend on port 8080...
echo.
echo Open your browser and visit:
echo http://localhost:8080
echo.
echo Login credentials:
echo Username: admin
echo Password: admin123
echo.
echo To stop the server, press Ctrl+C
echo.

cd frontend
python -m http.server 8080

pause
