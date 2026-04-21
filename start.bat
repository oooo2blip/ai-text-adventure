@echo off
echo ========================================
echo    AI文字冒险游戏 - 启动脚本
echo ========================================
echo.

cd /d "%~dp0"

if not exist "venv" (
    echo [INFO] 正在创建虚拟环境...
    python -m venv venv
    if errorlevel 1 (
        echo [ERROR] 创建虚拟环境失败，请确保已安装Python
        pause
        exit /b 1
    )
)

echo [INFO] 激活虚拟环境...
call venv\Scripts\activate.bat

echo [INFO] 检查并安装依赖...
pip install -r backend\requirements.txt -q
if errorlevel 1 (
    echo [ERROR] 安装依赖失败
    pause
    exit /b 1
)

if not exist ".env" (
    if exist ".env.example" (
        echo [INFO] 复制环境变量配置文件...
        copy .env.example .env >nul
        echo.
        echo [WARNING] 请编辑 .env 文件配置你的LLM API密钥！
        echo.
    )
)

echo [INFO] 启动服务器...
echo.
echo ========================================
echo    服务器已启动！
echo.
echo    访问地址: http://localhost:8000
echo    API文档: http://localhost:8000/docs
echo ========================================
echo.

cd backend
python main.py

pause
