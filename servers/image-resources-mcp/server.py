#!/usr/bin/env python3
"""
Image Resources MCP Server

A simple MCP server that exposes images from a directory as MCP resources.
Resources are dynamically discovered by scanning the images directory.
"""

import os
import json
from pathlib import Path
from typing import List
from fastmcp import FastMCP

# Determine image directory from environment or default to typst server images
IMAGE_DIR = os.getenv("IMAGE_INPUT_DIR")
if not IMAGE_DIR:
    # Default: use typst-mcp-server/images directory (contains symlinks to original images)
    server_dir = Path(__file__).parent.parent
    IMAGE_DIR = str(server_dir / "typst-mcp-server" / "images")
else:
    IMAGE_DIR = str(Path(IMAGE_DIR).resolve())

# Create FastMCP server
mcp = FastMCP(name="Image Resources MCP", version="1.0.0")


def get_image_files() -> List[str]:
    """Get list of image files in the image directory."""
    image_dir = Path(IMAGE_DIR)
    if not image_dir.exists():
        return []
    
    # Supported image extensions
    image_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp', '.tiff', '.JPG', '.JPEG', '.PNG'}
    
    image_files = []
    for file in image_dir.iterdir():
        if file.is_file() and file.suffix in image_extensions:
            image_files.append(file.name)
    
    return sorted(image_files)


@mcp.resource("image://{filename}")
def get_image_resource(filename: str) -> str:
    """
    Get an image resource by filename.
    
    Args:
        filename: Name of the image file
        
    Returns:
        JSON string with file:// URI and metadata
    """
    file_path = Path(IMAGE_DIR) / filename
    
    if not file_path.exists():
        return json.dumps({
            "error": f"Image not found: {filename}",
            "available": get_image_files()
        })
    
    uri = f"file://{file_path.resolve()}"
    mime_type = _get_mime_type(filename)
    
    return json.dumps({
        "uri": uri,
        "filename": filename,
        "path": str(file_path),
        "mimeType": mime_type,
        "size": file_path.stat().st_size
    })


def _get_mime_type(filename: str) -> str:
    """Get MIME type based on file extension."""
    ext = Path(filename).suffix.lower()
    mime_types = {
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.png': 'image/png',
        '.gif': 'image/gif',
        '.webp': 'image/webp',
        '.bmp': 'image/bmp',
        '.tiff': 'image/tiff'
    }
    return mime_types.get(ext, 'image/jpeg')


@mcp.tool()
def list_images() -> dict:
    """
    List all available images and their resource URIs.
    
    Returns a dictionary with:
    - count: number of images found
    - images: list of image filenames
    - directory: path to image directory
    - resources: list of resource URIs (image://{filename})
    """
    image_files = get_image_files()
    
    resources = [f"image://{img}" for img in image_files]
    
    return {
        "count": len(image_files),
        "images": image_files,
        "directory": IMAGE_DIR,
        "resources": resources
    }


if __name__ == "__main__":
    print(f"Image Resources MCP Server")
    print(f"Image directory: {IMAGE_DIR}")
    images = get_image_files()
    print(f"Found {len(images)} images")
    if images:
        print(f"Sample images: {images[:3]}")
    print("Starting server...")
    mcp.run()

