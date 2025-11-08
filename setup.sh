#!/bin/bash

echo "=================================="
echo "ZUS Coffee AI Assistant - Setup"
echo "=================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check Python version
echo "Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo -e "${GREEN}✓${NC} Python ${python_version} found"

# Check Node version
echo "Checking Node.js version..."
node_version=$(node --version 2>&1)
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓${NC} Node.js ${node_version} found"
else
    echo -e "${YELLOW}⚠${NC} Node.js not found. Frontend will need manual setup."
fi

echo ""
echo "=================================="
echo "Backend Setup"
echo "=================================="

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv venv
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓${NC} Virtual environment created"
else
    echo -e "${RED}✗${NC} Failed to create virtual environment"
    exit 1
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓${NC} Dependencies installed"
else
    echo -e "${RED}✗${NC} Failed to install dependencies"
    exit 1
fi

echo ""
echo "=================================="
echo "Frontend Setup"
echo "=================================="

# Check if frontend directory exists
if [ -d "frontend" ]; then
    cd frontend
    
    # Install npm dependencies
    echo "Installing Node.js dependencies..."
    npm install
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓${NC} Frontend dependencies installed"
    else
        echo -e "${RED}✗${NC} Failed to install frontend dependencies"
    fi
    
    cd ..
else
    echo -e "${YELLOW}⚠${NC} Frontend directory not found. Skipping frontend setup."
fi

echo ""
echo "=================================="
echo "Running Tests"
echo "=================================="

# Run tests
echo "Running test suite..."
pytest -v --tb=short
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓${NC} All tests passed"
else
    echo -e "${YELLOW}⚠${NC} Some tests failed. Please review the output above."
fi

echo ""
echo "=================================="
echo "Setup Complete!"
echo "=================================="
echo ""
echo "To start the backend server:"
echo "  1. source venv/bin/activate"
echo "  2. python main.py"
echo "  3. Open http://localhost:8000/docs"
echo ""
echo "To start the frontend:"
echo "  1. cd frontend"
echo "  2. npm start"
echo "  3. Open http://localhost:3000"
echo ""
echo "Happy coding! 🚀"