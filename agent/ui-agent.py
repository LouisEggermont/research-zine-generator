#!/usr/bin/env python3
"""
Gradio UI Demo for Zine Generator

A self-contained web interface for creating zines using MCP servers.
Features:
- Image upload and gallery
- Chat interface with LLM agent
- PDF preview and download
"""

import os
import re
import shutil
from pathlib import Path
from typing import Optional, Tuple

import gradio as gr
from langchain_azure_ai.chat_models import AzureAIChatCompletionsModel
from mcp_use import MCPAgent, MCPClient

# Paths
BASE_DIR = Path(__file__).parent.parent

# Try to import gradio_pdf for better PDF preview
try:
    from gradio_pdf import PDF as GradioPDF
    GRADIO_PDF_AVAILABLE = True
except ImportError:
    GRADIO_PDF_AVAILABLE = False
    print("Note: gradio-pdf not installed. Install with: pip install gradio-pdf")
    print("Falling back to alternative PDF preview methods.")

# Paths
IMAGE_INPUT_DIR = BASE_DIR / "assets" / "images" / "input"
PDF_OUTPUT_DIR = BASE_DIR / "servers" / "typst-mcp-server" / "output"

# Ensure directories exist
IMAGE_INPUT_DIR.mkdir(parents=True, exist_ok=True)
PDF_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Global agent and client instances (initialized once)
_agent: Optional[MCPAgent] = None
_client: Optional[MCPClient] = None


async def initialize_agent():
    """Initialize MCP client and agent (singleton pattern)."""
    global _agent, _client
    
    if _agent is not None and _client is not None:
        return _agent, _client
    
    try:
        # Validate environment variables (required, must be set in console)
        if "AZURE_INFERENCE_ENDPOINT" not in os.environ:
            raise ValueError("AZURE_INFERENCE_ENDPOINT environment variable not set. Please export it in your terminal before running.")
        if "AZURE_INFERENCE_CREDENTIAL" not in os.environ:
            raise ValueError("AZURE_INFERENCE_CREDENTIAL environment variable not set. Please export it in your terminal before running.")
        
        # Validate paths
        venv_python = BASE_DIR / ".venv" / "bin" / "python3"
        if not venv_python.exists():
            raise FileNotFoundError(f"Python virtual environment not found at {venv_python}")
        
        image_server = BASE_DIR / "servers" / "image-resources-mcp" / "server.py"
        if not image_server.exists():
            raise FileNotFoundError(f"Image resources server not found at {image_server}")
        
        typst_server = BASE_DIR / "servers" / "typst-mcp-server" / "server.py"
        if not typst_server.exists():
            raise FileNotFoundError(f"Typst server not found at {typst_server}")
        
        exif_server = BASE_DIR / "servers" / "exif-mcp" / "dist" / "server.js"
        if not exif_server.exists():
            raise FileNotFoundError(f"Exif server not found at {exif_server}")
        
        # MCP server configuration
        config = {
            "mcpServers": {
                "Image Resources MCP": {
                    "command": str(venv_python),
                    "args": [str(image_server)],
                    "env": {
                        "IMAGE_INPUT_DIR": str(IMAGE_INPUT_DIR)
                    }
                },
                "typst-zine-server": {
                    "command": str(venv_python),
                    "args": [str(typst_server)],
                    "env": {
                        "LOG_LEVEL": "WARNING",
                        "MCP_ROOT": str(IMAGE_INPUT_DIR)
                    }
                },
                "exif-mcp": {
                    "command": "node",
                    "args": [str(exif_server)]
                },
                # Optional servers - commented out by default
                # Uncomment and configure if you have these servers installed
                # "Image Analyzer MCP Server": {
                #     "command": str(venv_python),
                #     "args": [
                #         str(BASE_DIR / "servers" / "image-analyzer-mcp" / "image_analyzer_server.py")
                #     ],
                #     "env": {
                #         "OLLAMA_BASE_URL": "http://localhost:11434",
                #         "OLLAMA_MODEL": "llama3.2-vision:11b"
                #     },
                # },
                # "imagesorcery-mcp": {
                #     # "command": os.path.expanduser("~/.local/bin/imagesorcery-mcp"),
                #     "command": "imagesorcery-mcp",
                #     "args": []  # Required: args array must be present (even if empty)
                # }
            }
        }
        
        _client = MCPClient(config)
        
        # Create LLM
        try:
            llm = AzureAIChatCompletionsModel(
                endpoint=os.environ["AZURE_INFERENCE_ENDPOINT"],
                credential=os.environ["AZURE_INFERENCE_CREDENTIAL"],
                model="mistral-medium-2505"
            )
        except Exception as e:
            raise RuntimeError(f"Failed to initialize LLM: {str(e)}")
        
        # Create agent
        _agent = MCPAgent(
            llm=llm,
            client=_client,
            memory_enabled=True,
            disallowed_tools=["draw_arrows", "detect", "draw_circles", "draw_lines", "draw_rectangles", "draw_texts", "fill", "find", "ocr"],
            max_steps=20
        )
        
        # Set system prompt with dynamic paths
        image_base_path = str(IMAGE_INPUT_DIR)
        system_prompt = f"""
You are connected to MCP servers including:
1. **Image Resources MCP** - Provides access to images from the images/input directory
2. **typst-zine-server** - Provides the `create_zine` tool for generating zines

## Creating Zines

When the user wants to create a zine:

1. **List available images**: First call `list_images` from the Image Resources MCP server to see what images are available.

2. **Build the zine configuration**: Use this EXACT structure (from photo.json example):

```json
{{
  "format": "A5-portrait",
  "printReady": true,
  "title": "Your Title",
  "cover": {{
    "type": "image",
    "image": "{image_base_path}/filename.JPG"
  }},
  "pages": [
    {{
      "type": "text",
      "title": "Page Title",
      "content": "Text content here",
      "align": "left"
    }},
    {{
      "type": "image",
      "image": "{image_base_path}/filename.JPG",
      "caption": "Optional caption"
    }},
    {{
      "type": "image-text",
      "image": "{image_base_path}/filename.JPG",
      "text": "Text content here",
      "layout": "image-top"
    }},
    {{
      "type": "grid",
      "images": [
        "{image_base_path}/filename1.JPG",
        "{image_base_path}/filename2.JPG"
      ],
      "columns": 2,
      "gap": 3,
      "captions": ["Caption 1", "Caption 2"]
    }}
  ],
  "backCover": {{
    "type": "image",
    "image": "{image_base_path}/filename.JPG"
  }}
}}
```

**CRITICAL**: Use this exact structure. Do NOT create nested structures like `{{"layout": "single", "content": {{"image": {{...}}}}}}`. 
The correct structure uses `type` at the top level of each page object.

**Page Types**:
- `"text"`: requires `content` and optional `title`, `align`
- `"image"`: requires `image` (or `uri`), optional `caption`
- `"image-text"`: requires `image` (or `uri`) and `text`, optional `layout` ("image-top", "image-bottom", "image-left", "image-right")
- `"grid"`: requires `images` (or `uris`) array, optional `columns`, `gap`, `captions`

**Image Path Format**:
- Use **absolute paths** directly: `{image_base_path}/{{filename}}`
- Do NOT use `file://` URIs - just use the full absolute path as a string
- Base path: `{image_base_path}/`
- The generator accepts both `"image"` field (preferred) or `"uri"` field (backward compatibility)
- For grid pages, use `"images"` (preferred) or `"uris"` array

3. **Call create_zine**: Pass the complete config dict directly to the `create_zine` tool. DO NOT ask the user for the config - build it yourself using the images from step 1.

Always directly call tools instead of describing what you would do.

"""
        _agent.system_prompt = system_prompt
        
        return _agent, _client
    except Exception as e:
        error_msg = f"Failed to initialize agent: {str(e)}"
        print(f"Error: {error_msg}")
        raise RuntimeError(error_msg) from e


def get_image_files() -> list:
    """Get list of image files from input directory."""
    try:
        if not IMAGE_INPUT_DIR.exists():
            return []
        
        image_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp', '.tiff', '.JPG', '.JPEG', '.PNG'}
        image_files = []
        
        for file in IMAGE_INPUT_DIR.iterdir():
            try:
                if file.is_file() and file.suffix in image_extensions:
                    image_files.append((str(file), file.name))
            except (PermissionError, OSError) as e:
                # Skip files that can't be accessed
                print(f"Warning: Could not access {file}: {e}")
                continue
        
        return sorted(image_files, key=lambda x: x[1])
    except Exception as e:
        print(f"Error getting image files: {e}")
        return []


async def upload_image(files) -> Tuple[str, list]:
    """Handle image upload(s) and return status message and updated gallery.
    
    Args:
        files: Single file or list of files to upload
        
    Returns:
        Tuple of (status message, updated gallery list)
    """
    # Handle None or empty input
    if files is None:
        return "No file selected.", get_image_files()
    
    # Convert single file to list for consistent processing
    if not isinstance(files, list):
        files = [files]
    
    if len(files) == 0:
        return "No file selected.", get_image_files()
    
    try:
        # Check destination directory is writable
        if not IMAGE_INPUT_DIR.exists():
            try:
                IMAGE_INPUT_DIR.mkdir(parents=True, exist_ok=True)
            except (PermissionError, OSError) as e:
                return f"❌ Error: Cannot create input directory: {str(e)}", get_image_files()
        
        image_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp', '.tiff', '.JPG', '.JPEG', '.PNG'}
        uploaded_files = []
        failed_files = []
        
        for file in files:
            try:
                # Validate file path
                if not hasattr(file, 'name') or not file.name:
                    failed_files.append(("unknown", "Invalid file object"))
                    continue
                
                # Get filename
                filename = Path(file.name).name
                
                # Validate filename
                if not filename or filename == '.' or filename == '..':
                    failed_files.append((filename, "Invalid filename"))
                    continue
                
                # Check if it's an image
                file_ext = Path(filename).suffix
                if file_ext not in image_extensions:
                    failed_files.append((filename, f"Not a supported image format. Supported: {', '.join(sorted(image_extensions))}"))
                    continue
                
                # Check source file exists
                source_path = Path(file.name)
                if not source_path.exists():
                    failed_files.append((filename, "Source file not found"))
                    continue
                
                # Copy to input directory
                dest_path = IMAGE_INPUT_DIR / filename
                
                # Handle file overwrite
                if dest_path.exists():
                    # Append number if file exists
                    base = dest_path.stem
                    ext = dest_path.suffix
                    counter = 1
                    while dest_path.exists():
                        dest_path = IMAGE_INPUT_DIR / f"{base}_{counter}{ext}"
                        counter += 1
                
                # Copy file
                shutil.copy2(source_path, dest_path)
                uploaded_files.append(dest_path.name)
                
            except (PermissionError, OSError) as e:
                failed_files.append((filename if 'filename' in locals() else "unknown", f"Error copying: {str(e)}"))
            except Exception as e:
                failed_files.append((filename if 'filename' in locals() else "unknown", f"Error: {str(e)}"))
        
        # Build status message
        status_parts = []
        if uploaded_files:
            if len(uploaded_files) == 1:
                status_parts.append(f"✅ Uploaded {uploaded_files[0]} successfully!")
            else:
                status_parts.append(f"✅ Uploaded {len(uploaded_files)} images: {', '.join(uploaded_files)}")
        
        if failed_files:
            if len(failed_files) == 1:
                filename, error = failed_files[0]
                status_parts.append(f"❌ Failed to upload {filename}: {error}")
            else:
                status_parts.append(f"❌ Failed to upload {len(failed_files)} file(s)")
        
        if not status_parts:
            return "No files were processed.", get_image_files()
        
        return "\n".join(status_parts), get_image_files()
        
    except Exception as e:
        return f"❌ Error uploading files: {str(e)}", get_image_files()


def extract_pdf_path(response: str) -> Optional[str]:
    """Extract PDF path from agent response if zine was created."""
    if not response:
        return None
    
    try:
        # Look for PDF path patterns in the response
        # The response might contain something like "pdf_path: /path/to/file.pdf"
        # or "/path/to/file.pdf" or mention the output directory
        
        # Try to find absolute path patterns
        pdf_output_str = str(PDF_OUTPUT_DIR)
        base_dir_str = str(BASE_DIR)
        # Escape special regex characters in paths
        pdf_output_escaped = re.escape(pdf_output_str)
        base_dir_escaped = re.escape(base_dir_str)
        
        pdf_patterns = [
            r'pdf_path["\']?\s*:\s*["\']?([^\s"\']+\.pdf)',
            rf'({base_dir_escaped}[^\s"\']+\.pdf)',
            rf'({pdf_output_escaped}[^\s"\']+\.pdf)',
            r'saved to ([^\s"\']+\.pdf)',
            r'generated at ([^\s"\']+\.pdf)',
            r'created ([^\s"\']+\.pdf)',
        ]
        
        for pattern in pdf_patterns:
            match = re.search(pattern, response, re.IGNORECASE)
            if match:
                pdf_path = match.group(1)
                try:
                    if Path(pdf_path).exists():
                        return pdf_path
                except Exception:
                    continue
        
        # Fallback: check if any PDF was recently created in output directory
        # Look for the most recent PDF file
        if PDF_OUTPUT_DIR.exists():
            try:
                pdf_files = sorted(PDF_OUTPUT_DIR.glob("*.pdf"), key=lambda p: p.stat().st_mtime, reverse=True)
                if pdf_files:
                    # Check if it was created recently (within last 5 minutes)
                    import time
                    if time.time() - pdf_files[0].stat().st_mtime < 300:
                        return str(pdf_files[0])
            except (PermissionError, OSError):
                pass
    except Exception as e:
        print(f"Error extracting PDF path: {e}")
    
    return None


def get_latest_pdf() -> Optional[str]:
    """Get the most recently created PDF file."""
    try:
        if not PDF_OUTPUT_DIR.exists():
            return None
        
        pdf_files = sorted(PDF_OUTPUT_DIR.glob("*.pdf"), key=lambda p: p.stat().st_mtime, reverse=True)
        return str(pdf_files[0]) if pdf_files else None
    except (PermissionError, OSError) as e:
        print(f"Error accessing PDF output directory: {e}")
        return None


def refresh_gallery() -> list:
    """Refresh the image gallery."""
    return get_image_files()


async def clear_chat() -> Tuple[list, str]:
    """Clear the conversation history."""
    try:
        agent, _ = await initialize_agent()
        agent.clear_conversation_history()
        return [], ""
    except Exception as e:
        return [], f"Error clearing chat: {str(e)}"


# Create Gradio interface
with gr.Blocks(title="Zine Generator Demo", theme=gr.themes.Soft()) as demo:
    gr.Markdown("# 🎨 Zine Generator Demo")
    gr.Markdown("Upload images, chat with the AI, and create beautiful zines!")
    
    # State to track latest PDF
    latest_pdf_state = gr.State(value=None)
    
    with gr.Row():
        # Left column: Image gallery and upload
        with gr.Column(scale=1):
            gr.Markdown("## 📸 Images")
            
            # Image upload
            upload_btn = gr.UploadButton(
                "📤 Upload Images",
                file_types=["image"],
                file_count="multiple"
            )
            upload_status = gr.Textbox(label="Upload Status", interactive=False)
            
            # Image gallery
            image_gallery = gr.Gallery(
                label="Available Images",
                show_label=True,
                elem_id="gallery",
                columns=2,
                rows=3,
                height="400px"
            )
            
            # Refresh button
            refresh_btn = gr.Button("🔄 Refresh Gallery")
            
            # Initialize gallery
            upload_btn.upload(
                fn=upload_image,
                inputs=[upload_btn],
                outputs=[upload_status, image_gallery]
            )
            refresh_btn.click(
                fn=refresh_gallery,
                outputs=image_gallery
            )
            
            # Load images on startup
            demo.load(fn=refresh_gallery, outputs=image_gallery)
        
        # Center column: Chat interface
        with gr.Column(scale=2):
            gr.Markdown("## 💬 Chat with AI")
            
            chatbot = gr.Chatbot(
                label="Conversation",
                height=500,
                show_copy_button=True
            )
            
            with gr.Row():
                msg = gr.Textbox(
                    label="Message",
                    placeholder="Ask me to create a zine...",
                    scale=4,
                    container=False
                )
                submit_btn = gr.Button("Send", scale=1, variant="primary")
            
            with gr.Row():
                clear_btn = gr.Button("🗑️ Clear Chat")
            
            # Chat handlers
            async def user_message(user_msg, history):
                if not user_msg.strip():
                    return "", history
                return "", history + [[user_msg, None]]
            
            async def bot_response(history):
                if not history or not history[-1][0]:
                    return history, None
                
                try:
                    agent, _ = await initialize_agent()
                    user_msg = history[-1][0]
                    response = await agent.run(user_msg)
                    pdf_path = extract_pdf_path(response)
                    history[-1][1] = response
                    return history, pdf_path
                except ValueError as e:
                    # Configuration/environment errors
                    error_msg = f"❌ Configuration Error: {str(e)}\n\nPlease check your environment variables (AZURE_INFERENCE_ENDPOINT, AZURE_INFERENCE_CREDENTIAL)."
                    history[-1][1] = error_msg
                    return history, None
                except FileNotFoundError as e:
                    # Missing server files
                    error_msg = f"❌ Server Not Found: {str(e)}\n\nPlease ensure MCP servers are properly installed."
                    history[-1][1] = error_msg
                    return history, None
                except RuntimeError as e:
                    # LLM initialization errors
                    error_msg = f"❌ Initialization Error: {str(e)}"
                    history[-1][1] = error_msg
                    return history, None
                except Exception as e:
                    # Generic errors
                    error_msg = f"❌ Error: {str(e)}\n\nIf this persists, try refreshing the page or clearing the chat."
                    history[-1][1] = error_msg
                    return history, None
            
            msg.submit(
                fn=user_message,
                inputs=[msg, chatbot],
                outputs=[msg, chatbot],
                queue=False
            ).then(
                fn=bot_response,
                inputs=[chatbot],
                outputs=[chatbot, latest_pdf_state]
            )
            
            submit_btn.click(
                fn=user_message,
                inputs=[msg, chatbot],
                outputs=[msg, chatbot],
                queue=False
            ).then(
                fn=bot_response,
                inputs=[chatbot],
                outputs=[chatbot, latest_pdf_state]
            )
            
            clear_btn.click(
                fn=clear_chat,
                outputs=[chatbot, msg]
            )
        
        # Right column: PDF preview and download
        with gr.Column(scale=1):
            gr.Markdown("## 📄 PDF Preview")
            
            # Use gradio_pdf component (best option)
            if GRADIO_PDF_AVAILABLE:
                pdf_preview = GradioPDF(
                    label="PDF Preview",
                    interactive=False,
                    starting_page=1,
                    height=600
                )
            else:
                # Fallback: simple message if gradio_pdf not available
                pdf_preview = gr.HTML(
                    label="PDF Preview",
                    value='<div style="padding: 20px; text-align: center; color: #666;">PDF preview requires gradio-pdf. Install with: <code>pip install gradio-pdf</code></div>'
                )
            
            # File component for download
            pdf_download = gr.File(
                label="Download PDF",
                file_types=[".pdf"],
                type="filepath",
                visible=False
            )
            
            download_btn = gr.DownloadButton(
                "⬇️ Download PDF",
                visible=False
            )
            
            # Simple update function for PDF preview
            def update_pdf_preview(pdf_path_state):
                """Update PDF preview when new PDF is generated."""
                try:
                    pdf_path = None
                    
                    # Get PDF path
                    if pdf_path_state and Path(pdf_path_state).exists():
                        pdf_path = pdf_path_state
                    else:
                        # Fallback: try to get latest PDF
                        latest = get_latest_pdf()
                        if latest:
                            pdf_path = latest
                    
                    if pdf_path:
                        if GRADIO_PDF_AVAILABLE:
                            # Use gradio_pdf component
                            return (
                                pdf_path,  # PDF preview
                                pdf_path,  # Download file
                                gr.update(visible=True, value=pdf_path)  # Download button
                            )
                        else:
                            # Fallback message
                            error_html = '<div style="padding: 20px; text-align: center; color: #666;">PDF generated but preview requires gradio-pdf. Install with: <code>pip install gradio-pdf</code></div>'
                            return (
                                error_html,
                                pdf_path,
                                gr.update(visible=True, value=pdf_path)
                            )
                    else:
                        empty_msg = '<div style="padding: 20px; text-align: center; color: #666;">No PDF available yet. Generate a zine to see the preview here.</div>'
                        return (
                            empty_msg if not GRADIO_PDF_AVAILABLE else None,
                            None,
                            gr.update(visible=False)
                        )
                except Exception as e:
                    print(f"Error updating PDF preview: {e}")
                    error_html = f'<div style="padding: 20px; text-align: center; color: #ff6b6b;">Error: {str(e)}</div>'
                    return (
                        error_html if not GRADIO_PDF_AVAILABLE else None,
                        None,
                        gr.update(visible=False)
                    )
            
            # Handle PDF generation
            latest_pdf_state.change(
                fn=update_pdf_preview,
                inputs=[latest_pdf_state],
                outputs=[pdf_preview, pdf_download, download_btn]
            )
    
    # Initialize agent on startup (silently)
    async def init_on_load():
        try:
            await initialize_agent()
        except Exception as e:
            print(f"Warning: Failed to initialize agent on startup: {e}")
    
    demo.load(fn=init_on_load)


if __name__ == "__main__":
    # Launch the demo
    demo.queue()
    demo.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False
    )

