#!/bin/bash

echo "Setting up Web Scraper..."

if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

source venv/bin/activate

echo "Installing Python dependencies..."
pip install -r requirements.txt

echo "Installing Playwright browsers..."
playwright install chromium

if [ -d "frontend/node_modules" ]; then
    echo "Frontend already set up"
else
    echo "Setting up frontend..."
    cd frontend
    npm install
    npm run build
    cd ..
fi

echo "Starting server on http://localhost:8000"
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload