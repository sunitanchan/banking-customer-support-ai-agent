@echo off
setlocal
cd /d "%~dp0"
where streamlit >nul 2>nul
if errorlevel 1 (
  echo Streamlit is not installed. Install project dependencies with:
  echo   python -m pip install -r requirements.txt
  pause
  exit /b 1
)
streamlit run streamlit_app.py --server.port 8501
