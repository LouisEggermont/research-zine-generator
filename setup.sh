#!/bin/bash
# Setup script for Research Zine Generator
# This script automates the installation and setup process

set -e  # Exit on error

echo "🚀 Research Zine Generator - Setup Script"
echo "=========================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check Python version
echo "📋 Checking Python version..."
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 is not installed. Please install Python 3.8 or higher.${NC}"
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)

# Check minimum version (3.8)
if [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 8 ]); then
    echo -e "${RED}❌ Python 3.8 or higher is required. Found: $PYTHON_VERSION${NC}"
    exit 1
fi

# Check maximum version (3.13) - Python 3.14+ not yet supported by all dependencies
if [ "$PYTHON_MAJOR" -gt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -gt 13 ]); then
    echo -e "${YELLOW}⚠️  Python $PYTHON_VERSION is newer than the maximum supported version (3.13).${NC}"
    echo -e "${YELLOW}   Some dependencies (like pydantic-core) don't support Python 3.14+ yet.${NC}"
    echo ""
    
    # Check if alternative Python versions are available
    FOUND_ALTERNATIVE=false
    if command -v python3.13 &> /dev/null; then
        echo -e "${GREEN}✅ Found python3.13 - using it instead${NC}"
        PYTHON_CMD="python3.13"
        FOUND_ALTERNATIVE=true
    elif command -v python3.12 &> /dev/null; then
        echo -e "${GREEN}✅ Found python3.12 - using it instead${NC}"
        PYTHON_CMD="python3.12"
        FOUND_ALTERNATIVE=true
    fi
    
    if [ "$FOUND_ALTERNATIVE" = false ]; then
        echo -e "${RED}❌ No compatible Python version found (3.8-3.13).${NC}"
        echo -e "${YELLOW}   Please install Python 3.12 or 3.13:${NC}"
        echo -e "${YELLOW}   - macOS: brew install python@3.12${NC}"
        echo -e "${YELLOW}   - Or download from: https://www.python.org/downloads/${NC}"
        exit 1
    fi
else
    PYTHON_CMD="python3"
    echo -e "${GREEN}✅ Python $PYTHON_VERSION found${NC}"
fi
echo ""

# Check Node.js version
echo "📋 Checking Node.js version..."
if ! command -v node &> /dev/null; then
    echo -e "${YELLOW}⚠️  Node.js is not installed. exif-mcp server will not work.${NC}"
    echo -e "${YELLOW}   Install Node.js 18+ from https://nodejs.org/${NC}"
    NODE_AVAILABLE=false
else
    NODE_VERSION=$(node -v | sed 's/v//')
    NODE_MAJOR=$(echo $NODE_VERSION | cut -d. -f1)
    
    if [ "$NODE_MAJOR" -lt 18 ]; then
        echo -e "${YELLOW}⚠️  Node.js 18+ is recommended. Found: $NODE_VERSION${NC}"
        NODE_AVAILABLE=true
    else
        echo -e "${GREEN}✅ Node.js $NODE_VERSION found${NC}"
        NODE_AVAILABLE=true
    fi
fi
echo ""

# Get the script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Create virtual environment
echo "🐍 Creating Python virtual environment..."
if [ -d ".venv" ]; then
    echo -e "${YELLOW}⚠️  Virtual environment already exists. Skipping...${NC}"
    echo -e "${YELLOW}   (If you want to recreate it, delete .venv directory first)${NC}"
else
    $PYTHON_CMD -m venv .venv
    echo -e "${GREEN}✅ Virtual environment created with $PYTHON_CMD${NC}"
fi
echo ""

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source .venv/bin/activate
echo -e "${GREEN}✅ Virtual environment activated${NC}"
echo ""

# Upgrade pip
echo "📦 Upgrading pip..."
pip install --upgrade pip --quiet
echo -e "${GREEN}✅ pip upgraded${NC}"
echo ""

# Install Python dependencies
echo "📦 Installing Python dependencies..."
pip install -r agent/requirements.txt --quiet
echo -e "${GREEN}✅ Agent dependencies installed${NC}"

# Install server dependencies
echo "📦 Installing Image Resources MCP server dependencies..."
if [ -f "servers/image-resources-mcp/requirements.txt" ]; then
    pip install -r servers/image-resources-mcp/requirements.txt --quiet
    echo -e "${GREEN}✅ Image Resources MCP dependencies installed${NC}"
fi

echo "📦 Installing Typst MCP server dependencies..."
if [ -f "servers/typst-mcp-server/requirements.txt" ]; then
    pip install -r servers/typst-mcp-server/requirements.txt --quiet
    echo -e "${GREEN}✅ Typst MCP server dependencies installed${NC}"
fi

echo "📦 Installing Image Analyzer MCP server dependencies..."
if [ -f "servers/image-analyzer-mcp/requirements.txt" ]; then
    pip install -r servers/image-analyzer-mcp/requirements.txt --quiet
    echo -e "${GREEN}✅ Image Analyzer MCP dependencies installed${NC}"
fi

# Install typst (required by typst-mcp-server)
echo "📦 Installing Typst..."
pip install typst==0.14.1 --quiet
echo -e "${GREEN}✅ Typst installed${NC}"

# Install gradio-pdf (optional but recommended for PDF preview)
echo "📦 Installing gradio-pdf..."
pip install gradio-pdf --quiet
echo -e "${GREEN}✅ gradio-pdf installed${NC}"
echo ""

# Install and build exif-mcp (Node.js server)
if [ "$NODE_AVAILABLE" = true ]; then
    echo "📦 Installing exif-mcp dependencies..."
    if [ -d "servers/exif-mcp" ]; then
        cd servers/exif-mcp
        if [ -d "node_modules" ]; then
            echo -e "${YELLOW}⚠️  node_modules already exists. Skipping npm install...${NC}"
        else
            npm install --silent
            echo -e "${GREEN}✅ exif-mcp dependencies installed${NC}"
        fi
        
        echo "🔨 Building exif-mcp..."
        if [ -d "dist" ] && [ -f "dist/server.js" ]; then
            echo -e "${YELLOW}⚠️  Build already exists. Skipping...${NC}"
        else
            npm run build --silent
            echo -e "${GREEN}✅ exif-mcp built${NC}"
        fi
        cd "$SCRIPT_DIR"
    else
        echo -e "${YELLOW}⚠️  exif-mcp directory not found. Skipping...${NC}"
    fi
    echo ""
else
    echo -e "${YELLOW}⚠️  Skipping exif-mcp installation (Node.js not available)${NC}"
    echo ""
fi

# Environment variables setup instructions
echo "📝 Environment Variables Setup"
echo ""
echo -e "${YELLOW}⚠️  IMPORTANT: This application uses CONSOLE environment variables${NC}"
echo -e "${YELLOW}   You must set them in your terminal before running the application${NC}"
echo ""
CYAN='\033[0;36m'
echo -e "${CYAN}Required environment variables:${NC}"
echo -e "  ${CYAN}AZURE_INFERENCE_ENDPOINT${NC} - Your Azure AI endpoint URL"
echo -e "  ${CYAN}AZURE_INFERENCE_CREDENTIAL${NC} - Your Azure AI API key"
echo ""
echo -e "${CYAN}To set them (Linux/macOS):${NC}"
echo -e "  ${GREEN}export AZURE_INFERENCE_ENDPOINT=\"https://your-resource.services.ai.azure.com/models\"${NC}"
echo -e "  ${GREEN}export AZURE_INFERENCE_CREDENTIAL=\"your-api-key-here\"${NC}"
echo ""
echo -e "${CYAN}See .env.example for detailed setup instructions and permanent setup options.${NC}"
echo ""

# Validate critical paths
echo "🔍 Validating setup..."
VALIDATION_ERRORS=0

# Check if virtual environment Python exists
if [ ! -f ".venv/bin/python3" ]; then
    echo -e "${RED}❌ Virtual environment Python not found${NC}"
    VALIDATION_ERRORS=$((VALIDATION_ERRORS + 1))
fi

# Check if server files exist
if [ ! -f "servers/image-resources-mcp/server.py" ]; then
    echo -e "${RED}❌ Image Resources MCP server not found${NC}"
    VALIDATION_ERRORS=$((VALIDATION_ERRORS + 1))
fi

if [ ! -f "servers/typst-mcp-server/server.py" ]; then
    echo -e "${RED}❌ Typst MCP server not found${NC}"
    VALIDATION_ERRORS=$((VALIDATION_ERRORS + 1))
fi

if [ "$NODE_AVAILABLE" = true ] && [ ! -f "servers/exif-mcp/dist/server.js" ]; then
    echo -e "${YELLOW}⚠️  exif-mcp server not built. Run: cd servers/exif-mcp && npm run build${NC}"
fi

# Note: We don't check for .env file since we use console environment variables
# The .env.example file is just for reference

if [ $VALIDATION_ERRORS -eq 0 ]; then
    echo -e "${GREEN}✅ Setup validation passed${NC}"
else
    echo -e "${RED}❌ Setup validation found $VALIDATION_ERRORS error(s)${NC}"
fi
echo ""

# Success message
echo "=========================================="
echo -e "${GREEN}✅ Setup complete!${NC}"
echo ""
echo "Next steps:"
echo "1. Set environment variables in your terminal:"
echo "   export AZURE_INFERENCE_ENDPOINT=\"https://your-resource.services.ai.azure.com/models\""
echo "   export AZURE_INFERENCE_CREDENTIAL=\"your-api-key-here\""
echo ""
echo "2. Activate the virtual environment (if not already activated):"
echo "   source .venv/bin/activate"
echo ""
echo "3. Launch the application:"
echo "   python agent/ui-agent.py"
echo ""
echo "The web interface will be available at http://localhost:7860"
echo ""
echo -e "${YELLOW}Note: If you want to use optional servers (Image Analyzer, imagesorcery),${NC}"
echo -e "${YELLOW}      see the README.md for instructions on enabling them.${NC}"
echo ""

