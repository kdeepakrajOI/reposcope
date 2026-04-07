@echo off
echo Starting RepoScope Web UI...
echo.

REM Check if Streamlit is installed
python -c "import streamlit" 2>nul
if errorlevel 1 (
    echo Installing Streamlit...
    pip install streamlit plotly
)

echo.
echo Launching RepoScope...
echo The app will open in your browser automatically
echo Press Ctrl+C to stop the server
echo.

REM Launch Streamlit
streamlit run app.py

pause
