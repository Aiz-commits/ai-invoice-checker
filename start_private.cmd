@echo off
rem Private mode: invoices are read by the local AI only. Google is never offered.
rem The page can only be opened from this computer.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Installation missing. Follow "Run it yourself" in README.md first.
  pause
  exit /b 1
)
set PRIVATE_ONLY=1
echo Open Magnitude first, and wait until the model is ready.
echo Close this window to stop the app.
".venv\Scripts\python.exe" -m streamlit run app\Home.py --server.address 127.0.0.1 --server.port 8515 --browser.gatherUsageStats false --server.showEmailPrompt false
pause
