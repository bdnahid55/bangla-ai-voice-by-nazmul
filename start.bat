@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

set "HF_HUB_OFFLINE=1"
set "TRANSFORMERS_OFFLINE=1"
set "PYTHONIOENCODING=utf-8"

if not exist ".venv\Scripts\python.exe" goto missing_venv
if not exist "model\onnx\text_encoder.onnx" goto download_model
goto run_app

:missing_venv
echo [ERROR] Virtual environment not found. Run setup first:
echo   python -m venv .venv
echo   .venv\Scripts\pip install -r requirements.txt
echo   .venv\Scripts\python download_model.py
pause
exit /b 1

:download_model
echo [INFO] Local Bengali model not found yet. Downloading once, approx. 90 MB...
set "HF_HUB_OFFLINE=0"
".venv\Scripts\python.exe" download_model.py
if errorlevel 1 (
    echo [ERROR] Model download failed. Check your internet connection and retry.
    pause
    exit /b 1
)
set "HF_HUB_OFFLINE=1"
goto run_app

:run_app
echo Starting Bangla Voice Studio [100%% Offline]...
echo Opening http://127.0.0.1:7860 in your browser...
".venv\Scripts\python.exe" app.py
if errorlevel 1 (
    echo.
    echo [ERROR] Server stopped with an error. See the message above.
)
pause
