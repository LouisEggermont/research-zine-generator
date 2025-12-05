# Research Zine Generator

A self-contained web interface for creating beautiful zines using MCP (Model Context Protocol) servers. Upload images, chat with an AI agent, and generate print-ready PDF zines.

## Features

- 📸 **Image Gallery**: Upload and manage images through a web interface
- 💬 **AI Chat Interface**: Natural language interaction with LLM agent
- 📄 **PDF Generation**: Create print-ready zines with Typst
- 🎨 **Flexible Layouts**: Support for text, images, grids, and image-text combinations
- 🔧 **MCP Integration**: Uses Model Context Protocol servers for extensibility

## Quick Start

### Prerequisites

Before setting up the project, ensure you have the following installed:

- **Python 3.8 - 3.13** (Python 3.14+ is not yet supported due to dependency compatibility issues)

  - Download: https://www.python.org/downloads/
  - Beginner guide: https://wiki.python.org/moin/BeginnersGuide/Download
  - **Recommended**: Python 3.11 or 3.12 for best compatibility
  - **Minimum**: Python 3.8 (some features may be limited)
  - **Note**: Python 3.14 and newer are not supported yet as packages like `pydantic-core` don't support them. If you have Python 3.14+ installed, the setup script will try to find Python 3.13 or 3.12 if available.

- **Node.js 18 or higher**

  - Download: https://nodejs.org/en/download
  - **Recommended**: Node.js 18 or higher for full compatibility with exif-mcp server

- **Virtual environment** (will be created automatically by setup script)

### Setup (3 Steps)

1. **Download or obtain the project files**:

   - Extract the project files to a directory of your choice
   - Navigate to the project directory: `cd research-zine-generator`

2. **Run the setup script**:

   **Linux/macOS:**

   ```bash
   chmod +x setup.sh
   ./setup.sh
   ```

   **Windows (PowerShell):**

   ```powershell
   # Note: The setup script is a bash script. On Windows, you may need to:
   # 1. Use Git Bash, WSL, or Cygwin to run the script
   # 2. Or follow the Manual Setup instructions below
   ```

3. **Set environment variables** (required before launching):

   **Linux/macOS:**

   ```bash
   export AZURE_INFERENCE_ENDPOINT="https://your-resource.services.ai.azure.com/models"
   export AZURE_INFERENCE_CREDENTIAL="your-api-key-here"
   ```

   **Windows (PowerShell):**

   ```powershell
   $env:AZURE_INFERENCE_ENDPOINT="https://your-resource.services.ai.azure.com/models"
   $env:AZURE_INFERENCE_CREDENTIAL="your-api-key-here"
   ```

   > **Note:** The application uses console environment variables, not `.env` files. See `.env.example` for detailed setup instructions.

   > **Note on LLM Integration**: This project uses [LangChain](https://docs.langchain.com/) and [mcp-use](https://docs.mcp-use.com/) as a framework for creating agents/clients and orchestrating multiple LLMs and MCP servers. The current setup is configured for Azure AI Foundry, but other LLM providers are also supported:
   >
   > - **Azure AI**: Setup guide: https://learn.microsoft.com/en-us/azure/ai-foundry/how-to/develop/langchain
   > - **Other LLM options**: OpenAI, Anthropic, Google, and open-source models (like Ollama) are supported via mcp-use. See the [mcp-use LLM integration documentation](https://docs.mcp-use.com/python/agent/llm-integration) for configuration options.
   > - **Important**: Switching to a different LLM provider will require modifying the code in `agent/ui-agent.py` to use the appropriate LangChain adapter and configuration.

4. **Activate the virtual environment** (required before launching):

   **Linux/macOS:**

   ```bash
   source .venv/bin/activate
   ```

   **Windows (PowerShell):**

   ```powershell
   .venv\Scripts\activate
   ```

   **Windows (Command Prompt):**

   ```cmd
   .venv\Scripts\activate.bat
   ```

   > **Note**: The setup script automatically activates the virtual environment during setup. After closing your terminal or starting a new session, you'll need to activate it again before running the application.

5. **Launch the application**:
   ```bash
   python agent/ui-agent.py
   ```

The web interface will be available at `http://localhost:7860`

## Detailed Setup Instructions

### Manual Setup (if not using setup.sh)

If you prefer to set up manually or are on Windows without bash support, follow these steps:

1. **Create Python virtual environment**:

   **Linux/macOS:**

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

   **Windows (PowerShell):**

   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   ```

   **Windows (Command Prompt):**

   ```cmd
   python -m venv .venv
   .venv\Scripts\activate.bat
   ```

2. **Upgrade pip**:

   ```bash
   pip install --upgrade pip
   ```

3. **Install Python dependencies**:

   ```bash
   pip install -r agent/requirements.txt
   ```

4. **Install server dependencies**:

   ```bash
   # Image Resources MCP
   pip install -r servers/image-resources-mcp/requirements.txt

   # Typst MCP Server
   pip install -r servers/typst-mcp-server/requirements.txt

   # Image Analyzer MCP (optional, only if you plan to use it)
   pip install -r servers/image-analyzer-mcp/requirements.txt
   ```

5. **Install additional Python packages**:

   ```bash
   # Typst (required by typst-mcp-server)
   pip install typst==0.14.1

   # gradio-pdf (optional but recommended for PDF preview)
   pip install gradio-pdf
   ```

6. **Install and build exif-mcp** (Node.js server):

   ```bash
   cd servers/exif-mcp
   npm install
   npm run build
   cd ../..
   ```

   > **Note**: If Node.js is not installed, the exif-mcp server will not work. Install Node.js 18+ from https://nodejs.org/ if needed.

7. **Set environment variables** (required):

   The application uses **console environment variables**, not `.env` files. You must export them in your terminal before running the application.

   **Linux/macOS:**

   ```bash
   export AZURE_INFERENCE_ENDPOINT="https://your-resource.services.ai.azure.com/models"
   export AZURE_INFERENCE_CREDENTIAL="your-api-key-here"
   ```

   **Windows (PowerShell):**

   ```powershell
   $env:AZURE_INFERENCE_ENDPOINT="https://your-resource.services.ai.azure.com/models"
   $env:AZURE_INFERENCE_CREDENTIAL="your-api-key-here"
   ```

   > **Note:** See `.env.example` for detailed instructions and permanent setup options.

## Environment Variables

### Required (must be set as console environment variables)

- `AZURE_INFERENCE_ENDPOINT`: Your Azure AI endpoint URL
  - Get this from Azure AI Studio or Azure Portal
  - Format: `https://your-resource.services.ai.azure.com/models`
  - If endpoint has anything behind "/models", remove it
- `AZURE_INFERENCE_CREDENTIAL`: Your Azure AI API key
  - Get this from Azure AI Studio or Azure Portal

### Optional

> **Note**: These environment variables are hardcoded in the project code. If you want to use different values, you'll need to modify the code in `agent/ui-agent.py` directly.

- `OLLAMA_BASE_URL`: Ollama server URL (default: `http://localhost:11434`)
- `OLLAMA_MODEL`: Ollama model name (default: `llama3.2-vision:11b`)

These are only needed if you want to use the optional Image Analyzer MCP Server. If you want to use a different Ollama model or server, you'll need to update the server configuration in `agent/ui-agent.py`.

## MCP Servers

### Main Servers (Always Enabled)

- **Image Resources MCP**: Provides access to images from the `assets/images/input` directory
- **typst-zine-server**: Generates zines from JSON configurations
- **exif-mcp**: Extracts image metadata

### Optional Servers

These servers are commented out by default in `agent/ui-agent.py`. To enable them:

1. **Image Analyzer MCP Server**: Requires Ollama to be installed and running

   > **Note**: This server is based on code from [lucoo01/image-analyzer-mcp](https://github.com/lucoo01/image-analyzer-mcp), but has been adapted and translated for this project.

   **Setup Steps:**

   - Install Ollama: https://ollama.ai
   - Pull a vision model (the model must support vision/image understanding):
     ```bash
     ollama pull llama3.2-vision:11b
     ```
   - The default Ollama server address is `http://localhost:11434` (no configuration needed if using default)
   - **Important**: If you want to use a different vision model, you must:
     1. Pull the model: `ollama pull <model-name>`
     2. Update the model name in `agent/ui-agent.py` in the Image Analyzer server configuration
     3. Ensure the model you choose supports vision capabilities
   - Uncomment the server configuration in `agent/ui-agent.py`

2. **imagesorcery-mcp**: Requires separate installation

   > **Note**: `imagesorcery-mcp` cannot be installed via regular `pip`. It must be installed using `pipx` or other alternative methods.

   **Installation with pipx** (recommended):

   ```bash
   pipx install imagesorcery-mcp
   ```

   **Post-installation setup** (required):

   ```bash
   imagesorcery-mcp --post-install
   ```

   This step is crucial - it downloads the required models and attempts to install the clip Python package from GitHub.

   **Alternative installation methods**: See the [imagesorcery-mcp repository](https://github.com/sunriseapps/imagesorcery-mcp) for other installation options.

   After installation, uncomment the server configuration in `agent/ui-agent.py`

## Usage

1. **Upload Images**: Use the upload button to add images to the gallery
2. **Chat with AI**: Ask the AI to create a zine, for example:
   - "Create a zine with all my images"
   - "Make a photo essay zine with captions"
   - "Generate a zine with a grid layout"
3. **Download PDF**: Once generated, the PDF will appear in the preview panel for download

## Project Structure

```
research-zine-generator/
├── agent/
│   ├── ui-agent.py          # Main Gradio application (Python)
│   └── requirements.txt     # Python dependencies
├── assets/
│   └── images/
│       └── input/           # Upload images here (or via UI)
├── servers/
│   ├── image-resources-mcp/ # Image resource server (Python)
│   ├── typst-mcp-server/    # Zine generation server (Python)
│   ├── exif-mcp/            # Image metadata server (TypeScript/Node.js)
│   └── image-analyzer-mcp/  # Image analysis server (Python, optional)
├── examples/                # Example zine configurations (JSON)
├── logs/                    # Log files from MCP servers
├── .env.example            # Environment variable template (reference only)
├── setup.sh                # Automated setup script (Bash)
└── README.md               # This file

Language Breakdown:
- Python: agent/, servers/image-resources-mcp/, servers/typst-mcp-server/, servers/image-analyzer-mcp/
- TypeScript/Node.js: servers/exif-mcp/
- Bash: setup.sh
- JSON: examples/
```

## Troubleshooting

### "Python virtual environment not found"

- Run `python3 -m venv .venv` to create the virtual environment
- Make sure you're in the project root directory

### "Server not found" errors

- Ensure all server directories exist in `servers/`
- Run the setup script to install dependencies
- For exif-mcp, make sure `npm run build` was successful

### "AZURE_INFERENCE_ENDPOINT not set"

- **Important**: This application uses **console environment variables**, not `.env` files
- Set the environment variables in your terminal before running the application:
  - **Linux/macOS**: `export AZURE_INFERENCE_ENDPOINT="..."` and `export AZURE_INFERENCE_CREDENTIAL="..."`
  - **Windows (PowerShell)**: `$env:AZURE_INFERENCE_ENDPOINT="..."` and `$env:AZURE_INFERENCE_CREDENTIAL="..."`
- Verify the values are correct (use quotes in the export/set command)
- See the "Environment Variables" section above for detailed instructions

### PDF not appearing after generation

- Check the `servers/typst-mcp-server/output/` directory
- Look for error messages in the chat interface
- Verify Typst is installed: `pip install typst`

### Port 7860 already in use

- Change the port in `agent/ui-agent.py`:
  ```python
  demo.launch(server_port=7861)  # Use a different port
  ```

## Development

### Adding New MCP Servers

1. Add server directory to `servers/`
2. Install server dependencies
3. Add server configuration to `agent/ui-agent.py` in the `mcpServers` dict

### Testing

Test individual MCP servers using the MCP Inspector:

**Python servers:**

```bash
# Typst MCP Server
npx @modelcontextprotocol/inspector python servers/typst-mcp-server/server.py

# Image Resources MCP
npx @modelcontextprotocol/inspector python servers/image-resources-mcp/server.py

# Image Analyzer MCP (if enabled)
npx @modelcontextprotocol/inspector python servers/image-analyzer-mcp/image_analyzer_server.py
```

**Node.js servers:**

```bash
# exif-mcp
npx @modelcontextprotocol/inspector node servers/exif-mcp/dist/server.js
```

## Official Documentation

Links to official documentation for the technologies used in this project:

- **mcp-use**: Framework for creating agents/clients and orchestrating MCP servers
  - https://docs.mcp-use.com/home
- **FastMCP**: Fast Model Context Protocol server framework
  - https://gofastmcp.com/
- **Ollama**: For running local LLM models (optional, for Image Analyzer MCP)
  - https://docs.ollama.com/
- **Gradio**: Web interface framework
  - https://www.gradio.app/docs/python-client/introduction
- **LangChain**: LLM framework used for agent orchestration
  - https://docs.langchain.com/
