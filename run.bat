@echo off
echo Setting up Web Scraper...

if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

echo Activating virtual environment...
call venv\Scripts\activate.bat

echo Installing Python dependencies...
pip install -r requirements.txt

echo Installing Playwright browsers...
playwright install chromium

if exist "frontend\node_modules" (
    echo Frontend already set up
) else (
    echo Setting up frontend...
    cd frontend
    call npm install
    call npm run build
    cd ..
)

echo.
echo Starting server on http://localhost:8000
echo Press Ctrl+C to stop the server
echo.
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload