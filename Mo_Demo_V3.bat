@echo off
setlocal
cd /d "%~dp0"
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import streamlit, openpyxl, networkx, graphviz, sklearn" >nul 2>&1
if errorlevel 1 (
    echo Chua du thu vien. Hay lam theo phan Cai dat trong README.md.
    pause
    exit /b 1
)
echo CS217 V3 - http://127.0.0.1:8513
"%PY%" -m streamlit run app.py --server.address 127.0.0.1 --server.port 8513 --browser.gatherUsageStats false
if errorlevel 1 (
    echo Kiem tra xem demo da chay tai http://127.0.0.1:8513 chua.
    pause
    exit /b 1
)
