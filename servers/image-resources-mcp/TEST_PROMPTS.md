# Test Prompts for Image Resources MCP Server

Test prompts to verify the image resources server is working correctly.

## Basic Discovery

```
List all available images
```

Expected: Agent calls `list_images` tool, returns count and list of images.

## Using Resource URI

```
Show me what image://R1-02098-0002.JPG contains
```

Note: This might not work directly if image-analyzer expects absolute paths, but the agent should try to access the resource.

## Combining Tools

```
List all images and then analyze the first one using its absolute path
```

Expected:
1. Agent calls `list_images` from Image Resources MCP
2. Gets list of filenames
3. Constructs absolute path
4. Calls `analyze_image` from Image Analyzer MCP with absolute path

## Compare Approaches

```
How many images do I have available? 
What are their resource URIs?
```

Expected: Agent uses `list_images` tool to get count and resource URIs.

