"""
JSON to Typst code generator
Ported from TypeScript to Python
"""

import logging
import os
from pathlib import Path
from format_config import get_format_spec

logger = logging.getLogger(__name__)


def is_url(string: str) -> bool:
    """Check if string is a URL"""
    return string.startswith('http://') or string.startswith('https://')


def get_image_from_dict(d: dict) -> str:
    """
    Extract image path from a dictionary.
    
    Expects absolute paths in JSON config:
    - Absolute paths: /Users/.../images/input/file.JPG (required)
    - file:// URIs: file:///Users/.../images/input/file.JPG (converted to absolute)
    
    Does NOT support image:// URIs - JSON config must contain absolute paths.
    
    Args:
        d: Dictionary with "image" or "uri" field containing absolute path
    
    Returns:
        Absolute file path as string
        
    Raises:
        ValueError: If image:// URI is provided (should be absolute path instead)
    """
    path = d.get('image') or d.get('uri', '')
    # Ensure it's a string and strip any whitespace
    if path:
        path = str(path).strip()
    
    # Reject image:// URIs - JSON config must use absolute paths
    if path.startswith('image://'):
        raise ValueError(
            f"JSON config must use absolute paths, not image:// URIs. "
            f"Received: {path}. "
            f"Use absolute path like: /Users/.../images/input/filename.JPG"
        )
    
    # Handle file:// URIs (convert to absolute path)
    if path.startswith('file://'):
        # Remove file:// prefix and handle Windows paths
        file_path = path.replace('file://', '')
        if file_path.startswith('//'):
            # Windows absolute path: file:///C:/... becomes C:/...
            file_path = file_path[1:]
        return file_path
    
    # Return path as-is (should be absolute)
    return path


def get_relative_to_project_root(absolute_path: str, project_root: Path) -> str:
    """
    Convert absolute image path to relative path from PROJECT_ROOT.
    
    Since Typst compiles with root=PROJECT_ROOT, all paths in .typ files
    must be relative to PROJECT_ROOT. This makes the solution portable and
    works with any directory structure.
    
    Args:
        absolute_path: Absolute path like /Users/.../images/input/file.JPG
        project_root: Typst project root directory (where Typst compiles from)
        
    Returns:
        Relative path like 'images/input/file.JPG' or absolute path if can't be made relative
    """
    
    if not absolute_path or not project_root:
        logger.warning(f"Missing path or root: path={absolute_path}, root={project_root}")
        return absolute_path
    
    path_str = str(absolute_path).strip()
    
    # If it's a URL, return as-is
    if path_str.startswith('http://') or path_str.startswith('https://'):
        return path_str
    
    try:
        image_path = Path(path_str).resolve()
        root_path = Path(project_root).resolve()
        
        logger.debug(f"Converting path: {image_path}")
        logger.debug(f"  Project root: {root_path}")
        
        # Calculate relative path from project root
        relative = image_path.relative_to(root_path)
        relative_str = str(relative).replace('\\', '/')
        
        logger.debug(f"  Relative path: {relative_str}")
        
        # Verify the file exists
        if not image_path.exists():
            logger.error(f"  WARNING: Image file does not exist at: {image_path}")
        
        return relative_str
    except ValueError as e:
        # If paths can't be made relative (different drives on Windows, etc.)
        logger.error(f"Cannot make path relative: {path_str} from {project_root}")
        logger.error(f"  Error: {e}")
        logger.error(f"  Returning absolute path - Typst may fail to find it")
        return str(absolute_path)
    except (TypeError, Exception) as e:
        # If anything else fails, return original path
        logger.error(f"Unexpected error converting path: {e}")
        return path_str


def generate_markly_image_code(image_path: str, project_root: Path) -> str:
    """
    Generate markly print-ready image code.
    
    For print-ready mode, markly needs image data as bytes.
    Uses relative path from PROJECT_ROOT.
    
    Args:
        image_path: Absolute path to image file
        project_root: Typst project root directory
        
    Returns:
        Typst code: #markly.img-to-bleed(read("relative/path", encoding: none), markly-context)
    """
    relative_path = get_relative_to_project_root(image_path, project_root)
    relative_path = str(relative_path).replace('"', '\\"')
    return f'#markly.img-to-bleed(read("{relative_path}", encoding: none), markly-context)'


def generate_image_code(image_path: str, project_root: Path, context: str = "markup") -> str:
    """
    Generate Typst image code - accepts absolute paths as input.
    Converts to paths relative to PROJECT_ROOT since .typ files are compiled from there.

    Typst resolves paths relative to the location of the .typ file being compiled.
    Since we save .typ files to PROJECT_ROOT, we calculate paths relative to PROJECT_ROOT.

    IMPORTANT:
    - In MARKUP context (e.g., inside [...] content blocks or at top-level), prefix with '#'.
    - In CODE context (e.g., inside function argument lists like #grid(...)), DO NOT prefix with '#'.

    Args:
        image_path: Absolute path like /Users/.../images/input/file.JPG
        project_root: Typst project root directory (where .typ file will be saved)
        context: 'markup' (default) or 'code' depending on where the image() call will appear
    """
    
    # If this is a URL, use image("url") directly
    if is_url(image_path):
        escaped_url = image_path.replace('"', '\\"')
        return f'image("{escaped_url}")'

    # Calculate relative path from project root (where .typ file will be)
    rel = get_relative_to_project_root(image_path, project_root)
    rel = str(rel).replace('"', '\\"')
    
    logger.debug(f"Generated image code with relative path: {rel}")

    # Build image call depending on context
    if context == "code":
        # Already inside code (e.g., inside #grid(...)), no '#'
        return f'image("{rel}", width: 100%)'
    else:
        # In markup/content context, use '#'
        return f'#image("{rel}", width: 100%)'


def generate_markly_setup(config: dict) -> str:
    """Generate markly setup if print-ready mode is enabled"""
    if not config.get('printReady', False):
        return ''
    
    spec = get_format_spec(config['format'])
    
    return f"""// Print-ready setup with markly
#import "@preview/markly:0.3.0"

#let markly-context = markly.setup(
  stock-width: {spec['stock_width']}mm,
  stock-height: {spec['stock_height']}mm,
  content-width: {spec['content_width']}mm,
  content-height: {spec['content_height']}mm,
  margin-width: {spec['margin_width']}mm,
  margin-height: {spec['margin_height']}mm,
  bleed: {spec['bleed']}mm,
)

#show: markly.page-setup.with(markly-context)

"""


def generate_standard_setup(config: dict) -> str:
    """Generate standard page setup (non-print-ready)"""
    if config.get('printReady', False):
        return ''
    
    spec = get_format_spec(config['format'])
    
    return f"""// Standard page setup
#set page(
  width: {spec['content_width']}mm,
  height: {spec['content_height']}mm,
  margin: (
    x: {spec['margin_width']}mm,
    y: {spec['margin_height']}mm
  )
)

"""


def generate_cover(cover: dict, config: dict, project_root: Path) -> str:
    """Generate cover page"""
    if not cover:
        return ''
    
    code = '// Cover Page\n'
    cover_type = cover.get('type', 'text')
    
    image_path = get_image_from_dict(cover)
    
    if cover_type == 'image' and image_path:
        if config.get('printReady', False):
            code += f'{generate_markly_image_code(image_path, project_root)}\n\n'
        else:
            code += '#align(center + horizon)[\n'
            code += f'  {generate_image_code(image_path, project_root)}\n'
            code += ']\n\n'
    elif cover_type in ['text', 'image-text']:
        code += '#align(center + horizon)[\n'
        
        if image_path:
            # For image-text, we keep it in align block with text
            # Use a simpler image call without our helper
            rel = get_relative_to_project_root(image_path, project_root)
            code += f'  #image("{rel}", width: 80%)\n'
            code += '  #v(2em)\n'
        
        if cover.get('title'):
            code += '  #text(size: 24pt, weight: "bold")[\n'
            code += f'    {cover["title"]}\n'
            code += '  ]\n'
        
        if cover.get('subtitle'):
            code += '  #v(1em)\n'
            code += '  #text(size: 16pt)[\n'
            code += f'    {cover["subtitle"]}\n'
            code += '  ]\n'
        
        if cover.get('author'):
            code += '  #v(2em)\n'
            code += '  #text(size: 12pt, style: "italic")[\n'
            code += f'    {cover["author"]}\n'
            code += '  ]\n'
        
        code += ']\n\n'
    
    code += '#pagebreak()\n\n'
    return code


def generate_text_page(page: dict) -> str:
    """Generate text page"""
    code = '// Text Page\n'
    align = page.get('align', 'left')
    
    # Handle justify separately (not an #align() value in Typst)
    if align == 'justify':
        if page.get('title'):
            code += '#text(size: 18pt, weight: "bold")[\n'
            code += f'  {page["title"]}\n'
            code += ']\n'
            code += '#v(1em)\n\n'
        
        code += f'{page["content"]}\n\n'
    else:
        if page.get('title'):
            code += f'#align({align})[\n'
            code += '  #text(size: 18pt, weight: "bold")[\n'
            code += f'    {page["title"]}\n'
            code += '  ]\n'
            code += '  #v(1em)\n'
            code += ']\n\n'
        
        code += f'#align({align})[\n'
        code += f'  {page["content"]}\n'
        code += ']\n\n'
    
    code += '#pagebreak()\n\n'
    return code


def generate_image_page(page: dict, config: dict, project_root: Path) -> str:
    """Generate image page"""
    code = '// Image Page\n'
    image_path = get_image_from_dict(page)
    
    if config.get('printReady', False):
        code += f'{generate_markly_image_code(image_path, project_root)}\n'
    else:
        code += '#align(center + horizon)[\n'
        code += f'  {generate_image_code(image_path, project_root)}\n'
        code += ']\n'
    
    if page.get('caption'):
        code += '\n#align(center)[\n'
        code += '  #text(size: 10pt, style: "italic")[\n'
        code += f'    {page["caption"]}\n'
        code += '  ]\n'
        code += ']\n'
    
    code += '\n#pagebreak()\n\n'
    return code


def generate_image_text_page(page: dict, project_root: Path) -> str:
    """Generate image-text combination page"""
    layout = page.get('layout', 'image-top')
    image_path = get_image_from_dict(page)
    code = '// Image + Text Page\n'
    
    if layout == 'image-top':
        code += '#grid(\n'
        code += '  rows: (auto, 1fr),\n'
        code += '  gutter: 1em,\n'
        # Inside #grid(...), we are in code context
        code += f'  {generate_image_code(image_path, project_root, context="code")},\n'
        code += '  [\n'
        code += f'    {page["text"]}\n'
        code += '  ]\n'
        code += ')\n\n'
    elif layout == 'image-bottom':
        code += '#grid(\n'
        code += '  rows: (1fr, auto),\n'
        code += '  gutter: 1em,\n'
        code += '  [\n'
        code += f'    {page["text"]}\n'
        code += '  ],\n'
        code += f'  {generate_image_code(image_path, project_root, context="code")}\n'
        code += ')\n\n'
    elif layout == 'image-left':
        code += '#grid(\n'
        code += '  columns: (1fr, 1fr),\n'
        code += '  gutter: 1em,\n'
        code += f'  {generate_image_code(image_path, project_root, context="code")},\n'
        code += '  [\n'
        code += f'    {page["text"]}\n'
        code += '  ]\n'
        code += ')\n\n'
    elif layout == 'image-right':
        code += '#grid(\n'
        code += '  columns: (1fr, 1fr),\n'
        code += '  gutter: 1em,\n'
        code += '  [\n'
        code += f'    {page["text"]}\n'
        code += '  ],\n'
        code += f'  {generate_image_code(image_path, project_root, context="code")}\n'
        code += ')\n\n'
    
    code += '#pagebreak()\n\n'
    return code


def generate_grid_page(page: dict, project_root: Path) -> str:
    """Generate grid of images"""
    columns = page.get('columns', 2)
    gap = page.get('gap', 5)
    
    # Support both "uris" (conventional) and "images" (backward compatibility)
    # All should be absolute paths in JSON
    image_list_raw = page.get('uris') or page.get('images', [])
    image_list = [get_image_from_dict({'image': img}) if isinstance(img, str) else get_image_from_dict(img) for img in image_list_raw]
    
    code = '// Grid Page\n'
    code += '#grid(\n'
    code += f'  columns: {columns},\n'
    code += f'  gutter: {gap}mm,\n'
    
    for i, img in enumerate(image_list):
        # Inside #grid(...), we are in code context
        code += f'  {generate_image_code(img, project_root, context="code")}'
        if i < len(image_list) - 1:
            code += ','
        code += '\n'
    
    code += ')\n\n'
    
    if page.get('captions'):
        code += '#v(0.5em)\n'
        code += '#grid(\n'
        code += f'  columns: {columns},\n'
        code += f'  gutter: {gap}mm,\n'
        
        for i, caption in enumerate(page['captions']):
            code += f'  [#text(size: 9pt, style: "italic", fill: gray)[{caption}]]'
            if i < len(page['captions']) - 1:
                code += ','
            code += '\n'
        
        code += ')\n\n'
    
    code += '#pagebreak()\n\n'
    return code


def generate_page(page: dict, config: dict, project_root: Path) -> str:
    """Generate page based on type"""
    page_type = page.get('type', 'text')
    
    if page_type == 'text':
        return generate_text_page(page)
    elif page_type == 'image':
        return generate_image_page(page, config, project_root)
    elif page_type == 'image-text':
        return generate_image_text_page(page, project_root)
    elif page_type == 'grid':
        return generate_grid_page(page, project_root)
    else:
        return '// Unknown page type\n#pagebreak()\n\n'


def generate_back_cover(back_cover: dict, config: dict, project_root: Path) -> str:
    """Generate back cover"""
    if not back_cover:
        return ''
    
    code = '// Back Cover\n'
    cover_type = back_cover.get('type', 'blank')
    
    if cover_type == 'blank':
        code += '#pagebreak()\n\n'
        return code
    
    image_path = get_image_from_dict(back_cover)
    
    if cover_type == 'image' and image_path:
        if config.get('printReady', False):
            code += f'{generate_markly_image_code(image_path, project_root)}\n\n'
        else:
            code += '#align(center + horizon)[\n'
            code += f'  {generate_image_code(image_path, project_root)}\n'
            code += ']\n\n'
    elif cover_type == 'text' and back_cover.get('content'):
        code += '#align(center + horizon)[\n'
        code += f'  {back_cover["content"]}\n'
        code += ']\n\n'
    
    return code


def generate_typst(config: dict, project_root: Path) -> str:
    """
    Main generator function - converts JSON config to Typst code
    
    Args:
        config: Dictionary with zine configuration
        project_root: Typst project root directory (required - paths calculated relative to this)
    
    Returns:
        Generated Typst code as string
    """
    typst_code = '// Generated Typst code from JSON\n'
    typst_code += f'// Format: {config["format"]}\n'
    typst_code += f'// Print Ready: {config.get("printReady", False)}\n\n'
    
    # Add markly or standard setup
    if config.get('printReady', False):
        typst_code += generate_markly_setup(config)
    else:
        typst_code += generate_standard_setup(config)
    
    # Basic document settings
    typst_code += '// Document settings\n'
    typst_code += '#set text(font: "New Computer Modern", size: 11pt)\n'
    typst_code += '#set par(justify: true, leading: 0.65em)\n\n'
    
    # Generate cover
    if config.get('cover'):
        typst_code += generate_cover(config['cover'], config, project_root)
    
    # Generate all pages
    for i, page in enumerate(config.get('pages', []), 1):
        typst_code += f'// Page {i}\n'
        typst_code += generate_page(page, config, project_root)
    
    # Generate back cover
    if config.get('backCover'):
        typst_code += generate_back_cover(config['backCover'], config, project_root)
    
    return typst_code