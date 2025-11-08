Write-Host "=================================="
Write-Host "ZUS Coffee AI Assistant - Setup (Windows)"
Write-Host "=================================="
Write-Host ""

# Python
Write-Host "Checking Python version..."
python --version

# Node
Write-Host "Checking Node.js version..."
node --version
if ($LASTEXITCODE -ne 0) {
  Write-Host "Node.js not found. Frontend will need manual setup." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "=================================="
Write-Host "Backend Setup"
Write-Host "=================================="

# Create virtual environment
Write-Host "Creating virtual environment..."
python -m venv venv
if ($LASTEXITCODE -ne 0) { throw "Failed to create virtual environment" }

# Activate venv
Write-Host "Activating virtual environment..."
& "venv/Scripts/Activate.ps1"

# Upgrade pip and install deps
Write-Host "Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Failed to install Python dependencies" }

Write-Host ""
Write-Host "=================================="
Write-Host "Frontend Setup"
Write-Host "=================================="

if (Test-Path -Path "frontend") {
  Push-Location frontend
  Write-Host "Installing Node.js dependencies..."
  npm install
  if ($LASTEXITCODE -ne 0) { Write-Host "Failed to install frontend dependencies" -ForegroundColor Red }
  Pop-Location
} else {
  Write-Host "Frontend directory not found. Skipping frontend setup." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "=================================="
Write-Host "Running Tests"
Write-Host "=================================="

pytest -v --tb=short

Write-Host ""
Write-Host "=================================="
Write-Host "Setup Complete!"
Write-Host "=================================="
Write-Host ""
Write-Host "To start the backend server:" -ForegroundColor Cyan
Write-Host "  1. .\\venv\\Scripts\\Activate.ps1"
Write-Host "  2. python main.py"
Write-Host "  3. Open http://localhost:8000/docs"
Write-Host ""
Write-Host "To start the frontend:" -ForegroundColor Cyan
Write-Host "  1. cd frontend"
Write-Host "  2. npm start"
Write-Host "  3. Open http://localhost:3000"
Write-Host ""

