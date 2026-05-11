@echo off
chcp 65001 >nul
echo ==========================================
echo   财智通 v1.3.0 - 智能金融数据分析软件
echo ==========================================
echo.
echo 正在启动后端服务...

:: 启动后端
start "财智通-后端" cmd /c "cd /d "%~dp0backend" && python run.py"

:: 等待后端启动
timeout /t 3 /nobreak >nul

:: 启动前端开发服务器
echo 正在启动前端...
start "财智通-前端" cmd /c "cd /d "%~dp0frontend" && npx vite --host 0.0.0.0 --port 5173"

:: 打开浏览器
timeout /t 2 /nobreak >nul
start http://localhost:5173

echo.
echo 财智通已启动！
echo 后端: http://localhost:8000
echo 前端: http://localhost:5173
echo.
pause
