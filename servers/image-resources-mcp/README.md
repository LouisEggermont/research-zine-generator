# Image Resources MCP Server

A simple MCP server that exposes images from a directory as MCP resources.

## Features

- ✅ Dynamically lists images from `images/input/` directory
- ✅ Exposes each image as an MCP resource with `file://` URI
- ✅ Simple tool to list available images
- ✅ Automatic discovery - no configuration needed

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. (Optional) Set image directory via environment variable:
```bash
export IMAGE_INPUT_DIR=/path/to/images
```

If not set, defaults to `images/input/` relative to project root.

## Usage

### Running the Server

```bash
python server.py
```

### MCP Configuration

Add to your MCP client config:

```json
{
  "mcpServers": {
    "image-resources": {
      "command": "python",
      "args": ["/path/to/server.py"],
      "env": {
        "IMAGE_INPUT_DIR": "/path/to/images/input"
      }
    }
  }
}
```

### Available Resources

The server exposes each image as a resource with template:
- **Resource URI Template**: `image://{filename}`
- **Example**: `image://R1-02098-0002.JPG`
- **Returns**: JSON with `file://` URI and metadata

### Available Tools

- **list_images**: Returns count and list of all images

## How It Works

1. Scans `images/input/` directory (or path from `IMAGE_INPUT_DIR`)
2. Finds all image files (jpg, png, gif, etc.)
3. Exposes each as an MCP resource with `file://` URI
4. Resources are dynamically discovered on server start

## Example

Access an image resource:
```
Resource URI: image://R1-02098-0002.JPG
Returns: {
    "uri": "file:///.../images/input/R1-02098-0002.JPG",
    "filename": "R1-02098-0002.JPG",
    "path": "/.../images/input/R1-02098-0002.JPG",
    "mimeType": "image/jpeg",
    "size": 123456
}
```

Use the `list_images` tool to discover all available image resources.

