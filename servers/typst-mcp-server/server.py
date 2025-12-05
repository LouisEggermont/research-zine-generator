# to test run in same path as server.py
# npx @modelcontextprotocol/inspector
# command: python
# argument: pathtoserver.py
#!/usr/bin/env python3
"""
MCP Server for Typst Zine Generation (fastmcp version)
Exposes tools for creating print-ready zines from JSON configurations

This server follows FastMCP best practices:
- Pydantic schemas for all inputs/outputs (auto-generated JSON Schemas)
- Resource registration for generated PDFs and output directory
- Validation and discovery tools
- Style-based prompts for LLM guidance
- Comprehensive error handling with ToolError
"""

import json
import os
import sys
import logging
import traceback
import argparse
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.resources import FileResource, DirectoryResource, TextResource
from fastmcp.prompts.prompt import Message

# Try to load environment variables (optional)
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # dotenv not available, skip it
    pass

# Import our generator and types
from generator import generate_typst
from zine_types import (
    ZineConfigInput,
    ZineGenerationResult,
    ValidationResult,
    PreflightResult,
    StyleSpec,
    FormatCatalog,
    FormatInfo,
    PageLayoutSuggestion,
    GeneratedZineConfig
)
from format_config import get_format_spec, is_valid_format, get_available_formats

# Try to import typst - show helpful error if not available
try:
    import typst
except ImportError:
    print("ERROR: typst-py not installed. Run: pip install typst", file=sys.stderr)
    exit(1)


def setup_logging():
    """Set up detailed logging configuration following MCP conventions."""
    log_level = os.getenv("LOG_LEVEL", "INFO").upper()
    
    # Create logs directory
    log_dir = Path(__file__).parent / "logs"
    log_dir.mkdir(exist_ok=True)
    
    # Log filename (includes timestamp)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = log_dir / f"typst_zine_server_{timestamp}.log"
    
    # Configure log formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level))
    
    # Remove existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # File handler (debug and above)
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)
    
    # Console handler: send logs to stderr instead of stdout
    # Important: MCP stdio protocol uses stdout for JSON-RPC messages. Writing
    # arbitrary log lines to stdout will corrupt the protocol. Send console
    # logs to stderr so stdout stays reserved for MCP messages.
    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setLevel(getattr(logging, log_level))
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    logging.info(f"Logging initialized, log file: {log_file}")
    logging.info(f"Log level: {log_level}")
    
    return log_file


# Initialize logging
log_file = setup_logging()
logger = logging.getLogger(__name__)

# Log server startup info
logger.info("=" * 50)
logger.info("Typst Zine MCP server initializing...")
logger.info(f"Python version: {sys.version}")
logger.info(f"Current working directory: {os.getcwd()}")

# Initialize fastmcp server with error masking disabled for development
# Set mask_error_details=True in production for security
mcp = FastMCP(
    name="typst-zine-server",
    version="2.0.0",
    mask_error_details=os.getenv("MASK_ERROR_DETAILS", "false").lower() == "true"
)

# Get server directory
SERVER_DIR = Path(__file__).parent
OUTPUT_DIR = SERVER_DIR / "output"

# MCP_ROOT: directory containing images and where .typ files are saved
# This is the Typst project root - all paths in .typ files are relative to this
if "MCP_ROOT" in os.environ:
    MCP_ROOT = Path(os.environ["MCP_ROOT"]).resolve()
    logger.info(f"Using MCP_ROOT from environment: {MCP_ROOT}")
else:
    # Default: go up two levels from server directory to get to repo root
    # /path/to/repo/servers/typst-mcp-server -> /path/to/repo
    MCP_ROOT = (SERVER_DIR.parent.parent).resolve()
    logger.info(f"Using default MCP_ROOT (2 levels up from server): {MCP_ROOT}")

# Ensure output directory exists
OUTPUT_DIR.mkdir(exist_ok=True)

logger.info(f"Server directory: {SERVER_DIR}")
logger.info(f"MCP_ROOT (Typst project root): {MCP_ROOT}")
logger.info(f"Images can be anywhere within: {MCP_ROOT}")


# Path validation helpers
def validate_path_in_root(path_str: str, root: Path) -> Path:
    """
    Validate that a path is within MCP_ROOT for security.
    
    Args:
        path_str: Path string to validate
        root: Root directory that path must be within
        
    Returns:
        Resolved Path object
        
    Raises:
        ToolError: If path is outside root or doesn't exist
    """
    try:
        path = Path(path_str).resolve()
        root_resolved = root.resolve()
        
        # Check if path is within root
        try:
            path.relative_to(root_resolved)
        except ValueError:
            raise ToolError(
                f"Path is outside MCP_ROOT: {path_str}. "
                f"All paths must be within {root_resolved}"
            )
        
        return path
    except Exception as e:
        if isinstance(e, ToolError):
            raise
        raise ToolError(f"Invalid path: {path_str}. Error: {str(e)}")


def extract_image_paths_from_config(config: Dict[str, Any]) -> List[str]:
    """
    Extract all image paths from a zine configuration.
    
    Args:
        config: Zine configuration dictionary
        
    Returns:
        List of image path strings
    """
    image_paths = []
    
    # Helper to extract image from dict (handles 'image' and 'uri' fields)
    def get_image_from_dict(d: Dict[str, Any]) -> Optional[str]:
        return d.get('image') or d.get('uri')
    
    # Check cover
    if config.get('cover'):
        img = get_image_from_dict(config['cover'])
        if img:
            image_paths.append(img)
    
    # Check back cover
    if config.get('backCover'):
        img = get_image_from_dict(config['backCover'])
        if img:
            image_paths.append(img)
    
    # Check pages
    for page in config.get('pages', []):
        page_type = page.get('type', '')
        
        if page_type == 'image':
            img = get_image_from_dict(page)
            if img:
                image_paths.append(img)
        elif page_type == 'image-text':
            img = get_image_from_dict(page)
            if img:
                image_paths.append(img)
        elif page_type == 'grid':
            # Grid pages can have 'images' or 'uris' field
            imgs = page.get('uris') or page.get('images', [])
            for img in imgs:
                if isinstance(img, str):
                    image_paths.append(img)
                elif isinstance(img, dict):
                    img_path = get_image_from_dict(img)
                    if img_path:
                        image_paths.append(img_path)
    
    return image_paths


# Register outputs directory as DirectoryResource at startup
if OUTPUT_DIR.exists():
    outputs_resource = DirectoryResource(
        uri="file://outputs",  # Simple URI identifier for MCPAgent discovery
        path=OUTPUT_DIR,        # Absolute path for server file operations
        name="Generated Zine Outputs",
        description="Directory containing generated PDF files and Typst source files",
        tags=["outputs", "files"]
    )
    mcp.add_resource(outputs_resource)
    logger.info(f"Registered outputs directory resource: file://outputs (path: {OUTPUT_DIR})")


def register_example_resources():
    """Register example JSON configs as text resources.
    
    Uses file:// URIs so MCPAgent can convert them to discoverable tools.
    """
    EXAMPLES_DIR = SERVER_DIR.parent.parent / "examples"
    
    example_files = [
        ("photo.json", "Photo Essay Example", "Example zine configuration for a photo essay with various page types"),
        ("simple.json", "Simple Text Zine Example", "Example zine configuration for a simple text-only zine")
    ]
    
    for filename, name, description in example_files:
        example_path = EXAMPLES_DIR / filename
        if example_path.exists():
            try:
                content = example_path.read_text(encoding="utf-8")
                # Use file:// URI so MCPAgent can convert to tool
                resource = TextResource(
                    uri=f"file://{example_path.as_posix()}",
                    name=name,
                    description=description,
                    text=content,
                    mime_type="application/json",
                    tags=["example", "template", "config"]
                )
                mcp.add_resource(resource)
                logger.info(f"Registered example resource: file://{example_path.as_posix()}")
            except Exception as e:
                logger.warning(f"Failed to register example resource {filename}: {e}")


def register_catalog_resources():
    """Register style and format catalogs as text resources.
    
    Must be called after STYLE_SPECS is defined.
    """
    # Style catalog
    try:
        styles_dict = {}
        for style_name, style in STYLE_SPECS.items():
            styles_dict[style_name] = style.model_dump()
        
        style_catalog = json.dumps({
            "styles": styles_dict,
            "count": len(styles_dict),
            "available_styles": list(styles_dict.keys())
        }, indent=2)
        
        style_resource = TextResource(
            uri="catalog://styles",
            name="Style Catalog",
            description="Complete catalog of available zine styles with specifications",
            text=style_catalog,
            mime_type="application/json",
            tags=["catalog", "style"]
        )
        mcp.add_resource(style_resource)
        logger.info("Registered style catalog resource: catalog://styles")
    except Exception as e:
        logger.warning(f"Failed to register style catalog: {e}")
    
    # Format catalog
    try:
        formats_dict = {}
        for fmt_name in get_available_formats():
            try:
                spec = get_format_spec(fmt_name)
                formats_dict[fmt_name] = spec
            except Exception:
                pass
        
        format_catalog = json.dumps({
            "formats": formats_dict,
            "count": len(formats_dict),
            "supported_formats": list(formats_dict.keys())
        }, indent=2)
        
        format_resource = TextResource(
            uri="catalog://formats",
            name="Format Catalog",
            description="Complete catalog of available page formats with dimensions",
            text=format_catalog,
            mime_type="application/json",
            tags=["catalog", "format"]
        )
        mcp.add_resource(format_resource)
        logger.info("Registered format catalog resource: catalog://formats")
    except Exception as e:
        logger.warning(f"Failed to register format catalog: {e}")


# Register example resources at startup
register_example_resources()


@mcp.tool()
async def create_zine(config: ZineConfigInput) -> ZineGenerationResult:
    """
    Generate a print-ready zine from JSON configuration.
    
    This tool generates a Typst document and compiles it to PDF. Images should be
    referenced using absolute paths. All images must be within MCP_ROOT for security.
    The generated PDF and Typst source are saved to the output directory.
    
    Example:
        config = {
            "format": "A5-portrait",
            "printReady": true,
            "title": "My Zine",
            "pages": [
                {"type": "text", "content": "Hello world"},
                {"type": "image", "image": "/path/to/image.jpg"}
            ]
        }
    
    Args:
        config: Zine configuration with format, title, pages, and optional cover/backCover
        
    Returns:
        ZineGenerationResult with success status, file paths, and metadata
        
    Raises:
        ToolError: If validation fails or generation encounters errors
    """
    logger.info("=" * 50)
    logger.info("create_zine called")
    logger.debug(f"Config received: {config.model_dump_json(indent=2) if hasattr(config, 'model_dump_json') else config}")
    
    try:
        # Convert Pydantic model to dict for generator
        config_dict = config.model_dump()
        
        logger.info(f"Creating zine: {config.title}")
        logger.info(f"Format: {config.format}")
        logger.info(f"Print ready: {config.printReady}")
        logger.debug(f"Pages count: {len(config.pages)}")
        logger.info(f"Using MCP_ROOT for image resolution: {MCP_ROOT}")
        
        # Validate format
        if not is_valid_format(config.format):
            raise ToolError(
                f"Invalid format: {config.format}. "
                f"Available formats: {', '.join(get_available_formats())}"
            )
        
        # Validate and check image paths exist
        image_paths = extract_image_paths_from_config(config_dict)
        missing_files = []
        for img_path in image_paths:
            # Skip URLs
            if img_path.startswith('http://') or img_path.startswith('https://'):
                continue
            
            try:
                validated_path = validate_path_in_root(img_path, MCP_ROOT)
                if not validated_path.exists():
                    missing_files.append(str(img_path))
            except ToolError:
                missing_files.append(img_path)
        
        if missing_files:
            raise ToolError(
                f"Missing image files: {', '.join(missing_files[:5])}"
                + (f" (and {len(missing_files) - 5} more)" if len(missing_files) > 5 else "")
            )
        
        # Generate Typst code
        logger.info("Generating Typst code...")
        typst_code = generate_typst(config_dict, project_root=MCP_ROOT)
        logger.debug(f"Generated Typst code length: {len(typst_code)} characters")
        
        # Log a sample of the generated code to debug paths
        logger.debug("Sample of generated Typst code (first 500 chars):")
        logger.debug(typst_code[:500])
        
        # Save .typ file to MCP_ROOT
        # This is necessary because Typst resolves all paths relative to the .typ file location
        title = config.title.replace(" ", "_")[:50]  # Sanitize filename
        typ_path = MCP_ROOT / f"{title}.typ"
        logger.info(f"Saving Typst file to MCP_ROOT: {typ_path}")
        typ_path.write_text(typst_code, encoding="utf-8")
        logger.debug(f"Typst file saved successfully")
        
        # Compile with native typst-py using Compiler class
        logger.info(f"Compiling Typst to PDF...")
        logger.debug(f"Compiling from: {typ_path}")
        logger.debug(f"Using Typst root parameter: {MCP_ROOT}")
        try:
            # Use Compiler class WITH root parameter
            # Since the .typ file is in MCP_ROOT and uses relative paths,
            # the root parameter tells Typst where to resolve those paths from
            compiler = typst.Compiler(str(typ_path), root=str(MCP_ROOT))
            pdf_bytes = compiler.compile(ppi=144.0)
            logger.info(f"PDF compiled successfully, size: {len(pdf_bytes)} bytes")
        except Exception as compile_error:
            logger.error(f"Typst compilation failed: {compile_error}")
            logger.error(f"Compilation traceback: {traceback.format_exc()}")
            raise ToolError(f"Typst compilation failed: {str(compile_error)}")
        
        # Save PDF to output directory
        pdf_path = OUTPUT_DIR / f"{title}.pdf"
        logger.info(f"Saving PDF to output directory: {pdf_path}")
        pdf_path.write_bytes(pdf_bytes)
        
        # Also save a copy of the .typ file to output directory for reference
        typ_output_path = OUTPUT_DIR / f"{title}.typ"
        typ_output_path.write_text(typst_code, encoding="utf-8")
        logger.debug(f"Saved .typ copy to output directory: {typ_output_path}")
        
        # Register PDF as FileResource
        pdf_resource = FileResource(
            uri=f"file://{pdf_path.as_posix()}",
            path=pdf_path,
            name=f"Generated Zine: {config.title}",
            description=f"Generated PDF zine: {config.title} ({len(config.pages)} pages, {config.format})",
            mime_type="application/pdf",
            tags=["zine", "pdf", "output"]
        )
        mcp.add_resource(pdf_resource)
        logger.info(f"Registered PDF resource: file://{pdf_path.as_posix()}")
        
        # Calculate size
        size_kb = len(pdf_bytes) // 1024
        page_count = len(config.pages) + (1 if config.cover else 0) + (1 if config.backCover else 0)
        logger.info(f"Zine created successfully: {size_kb} KB, {page_count} pages")
        
        # Return success result
        result = ZineGenerationResult(
            success=True,
            pdf_path=str(pdf_path),
            typ_path=str(typ_path),
            size_kb=size_kb,
            pages=page_count
        )
        logger.debug(f"Returning result: {result.model_dump_json(indent=2)}")
        return result
        
    except ToolError:
        # Re-raise ToolError as-is
        raise
    except Exception as e:
        # Log full error details
        logger.error(f"Error creating zine: {e}")
        logger.error(f"Error type: {type(e).__name__}")
        logger.error(f"Full traceback: {traceback.format_exc()}")
        
        # Convert to ToolError for consistent error handling
        raise ToolError(f"Failed to create zine: {str(e)}")


def _validate_zine_config_logic(config: ZineConfigInput) -> ValidationResult:
    """
    Internal validation logic for zine configuration.
    
    This helper function contains the actual validation logic that can be
    reused by both validate_zine_config tool and preflight_check tool.
    
    Args:
        config: Zine configuration to validate
        
    Returns:
        ValidationResult with validation status, errors, and warnings
    """
    errors = []
    warnings = []
    
    try:
        # Pydantic validation already happened when config was created
        # But we can check business rules
        
        # Check format
        format_valid = is_valid_format(config.format)
        format_description = None
        if format_valid:
            try:
                spec = get_format_spec(config.format)
                format_description = f"{config.format}: {spec['content_width']}mm × {spec['content_height']}mm"
            except Exception:
                pass
        
        if not format_valid:
            errors.append(f"Invalid format: {config.format}")
        
        # Check title
        if not config.title or len(config.title.strip()) == 0:
            errors.append("Title cannot be empty")
        
        # Check pages
        if len(config.pages) == 0:
            warnings.append("No pages specified - zine will be empty")
        
        # Check page types
        valid_page_types = {'text', 'image', 'image-text', 'grid'}
        for i, page in enumerate(config.pages):
            page_type = page.get('type', '')
            if page_type not in valid_page_types:
                errors.append(f"Page {i+1}: Invalid page type '{page_type}'. Must be one of: {', '.join(valid_page_types)}")
        
        # Check grid pages have images
        for i, page in enumerate(config.pages):
            if page.get('type') == 'grid':
                images = page.get('uris') or page.get('images', [])
                if not images or len(images) == 0:
                    errors.append(f"Page {i+1}: Grid page must have at least one image")
        
        valid = len(errors) == 0
        
        return ValidationResult(
            valid=valid,
            errors=errors,
            warnings=warnings,
            format_valid=format_valid,
            format_description=format_description
        )
        
    except Exception as e:
        logger.error(f"Validation error: {e}")
        return ValidationResult(
            valid=False,
            errors=[f"Validation exception: {str(e)}"],
            warnings=warnings,
            format_valid=False
        )


@mcp.tool()
async def validate_zine_config(config: ZineConfigInput) -> ValidationResult:
    """
    Validate a zine configuration for correctness.
    
    Checks Pydantic validation, format validity, and basic business rules.
    Does not check file existence (use preflight_check for that).
    
    Args:
        config: Zine configuration to validate
        
    Returns:
        ValidationResult with validation status, errors, and warnings
    """
    return _validate_zine_config_logic(config)


@mcp.tool()
async def list_available_formats() -> FormatCatalog:
    """
    List all available page formats with their dimensions.
    
    Returns:
        FormatCatalog with all available formats and their specifications
    """
    formats = {}
    for fmt_name in get_available_formats():
        try:
            spec = get_format_spec(fmt_name)
            formats[fmt_name] = FormatInfo(
                format_name=fmt_name,
                content_width_mm=spec['content_width'],
                content_height_mm=spec['content_height'],
                bleed_mm=spec['bleed'],
                description=f"{spec['content_width']}mm × {spec['content_height']}mm"
            )
        except Exception as e:
            logger.warning(f"Error getting spec for format {fmt_name}: {e}")
            # Skip formats with errors rather than creating invalid FormatInfo
    
    return FormatCatalog(
        formats=formats,
        count=len(formats),
        supported_formats=list(formats.keys())
    )




@mcp.tool()
async def preflight_check(config: ZineConfigInput) -> PreflightResult:
    """
    Perform comprehensive preflight check before generation.
    
    Validates configuration AND checks that all referenced image files exist.
    This is the recommended check before calling create_zine.
    
    Args:
        config: Zine configuration to check
        
    Returns:
        PreflightResult with readiness status, missing files, and validation results
    """
    errors = []
    warnings = []
    missing_files = []
    
    # First, validate config structure using the shared validation logic
    try:
        validation = _validate_zine_config_logic(config)
        if not validation.valid:
            errors.extend(validation.errors)
        warnings.extend(validation.warnings)
    except Exception as e:
        errors.append(f"Configuration validation failed: {str(e)}")
    
    # Check file existence
    config_dict = config.model_dump()
    image_paths = extract_image_paths_from_config(config_dict)
    
    found_count = 0
    for img_path in image_paths:
        # Skip URLs
        if img_path.startswith('http://') or img_path.startswith('https://'):
            found_count += 1
            continue
        
        try:
            validated_path = validate_path_in_root(img_path, MCP_ROOT)
            if validated_path.exists():
                found_count += 1
            else:
                missing_files.append(img_path)
                errors.append(f"Image file not found: {img_path}")
        except ToolError as e:
            missing_files.append(img_path)
            errors.append(str(e))
    
    ready = len(errors) == 0
    
    return PreflightResult(
        ready=ready,
        valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        missing_files=missing_files,
        found_files=found_count,
        total_images=len(image_paths)
    )


# Style definitions for prompts
STYLE_SPECS: Dict[str, StyleSpec] = {
    "documentary": StyleSpec(
        name="documentary",
        description="Photo-first, restrained typography, minimal captions.",
        preferred_format="A5-portrait",
        caption_tone="documentary",
        page_mix={"image": 0.4, "image-text": 0.4, "grid": 0.15, "text": 0.05},
        image_rules={
            "bleed_cover": True,
            "default_image_size": "large",
            "landscape_prefers": ["image", "grid"],
            "portrait_prefers": ["image-text", "image"]
        },
        grid_defaults={"columns": 2, "gap_mm": 4},
        pacing={"max_same_type_run": 3, "min_text_pages": 1}
    ),
    "minimalist": StyleSpec(
        name="minimalist",
        description="Clean layouts, ample whitespace, restrained use of images.",
        preferred_format="A5-portrait",
        caption_tone="minimal",
        page_mix={"text": 0.3, "image": 0.3, "image-text": 0.3, "grid": 0.1},
        image_rules={
            "bleed_cover": False,
            "default_image_size": "medium",
            "landscape_prefers": ["image-text"],
            "portrait_prefers": ["image-text", "text"]
        },
        grid_defaults={"columns": 2, "gap_mm": 8},
        pacing={"max_same_type_run": 2, "min_text_pages": 2}
    ),
    "editorial": StyleSpec(
        name="editorial",
        description="Magazine-style layouts, balanced text and images, varied page types.",
        preferred_format="A4-portrait",
        caption_tone="editorial",
        page_mix={"image-text": 0.4, "text": 0.3, "image": 0.2, "grid": 0.1},
        image_rules={
            "bleed_cover": True,
            "default_image_size": "medium",
            "landscape_prefers": ["image-text", "grid"],
            "portrait_prefers": ["image-text", "text"]
        },
        grid_defaults={"columns": 3, "gap_mm": 5},
        pacing={"max_same_type_run": 2, "min_text_pages": 3}
    ),
    "artistic": StyleSpec(
        name="artistic",
        description="Creative layouts, varied image sizes, experimental page arrangements.",
        preferred_format="A5-landscape",
        caption_tone="artistic",
        page_mix={"image": 0.35, "grid": 0.3, "image-text": 0.25, "text": 0.1},
        image_rules={
            "bleed_cover": True,
            "default_image_size": "large",
            "landscape_prefers": ["image", "grid"],
            "portrait_prefers": ["grid", "image"]
        },
        grid_defaults={"columns": 2, "gap_mm": 3},
        pacing={"max_same_type_run": 4, "min_text_pages": 0}
    )
}


# Register catalog resources after STYLE_SPECS is defined
register_catalog_resources()


@mcp.prompt()
def zine_style_guide(style_name: str) -> Message:
    """
    Generate guidance for creating a zine in a specific style.
    
    Returns a description of the style's characteristics, format preferences,
    page mix recommendations, and layout guidelines.
    
    Args:
        style_name: Name of the style (e.g., 'documentary', 'minimalist', 'editorial', 'artistic')
        
    Returns:
        Formatted guidance text describing the style
    """
    style = STYLE_SPECS.get(style_name.lower())
    if not style:
        available = ', '.join(STYLE_SPECS.keys())
        content = f"Unknown style: {style_name}. Available styles: {available}"
    else:
        page_mix_str = ', '.join([f"{k}: {v*100:.0f}%" for k, v in style.page_mix.items()])
        
        content = f"""Style: {style.name}

Description: {style.description}

Recommended Format: {style.preferred_format}
Caption Tone: {style.caption_tone}

Page Type Distribution:
{page_mix_str}

Image Rules:
- Cover with bleed: {style.image_rules['bleed_cover']}
- Default image size: {style.image_rules['default_image_size']}
- Landscape images prefer: {', '.join(style.image_rules['landscape_prefers'])}
- Portrait images prefer: {', '.join(style.image_rules['portrait_prefers'])}

Grid Defaults:
- Columns: {style.grid_defaults['columns']}
- Gap: {style.grid_defaults['gap_mm']}mm

Pacing Guidelines:
- Maximum consecutive pages of same type: {style.pacing['max_same_type_run']}
- Minimum text pages: {style.pacing['min_text_pages']}
"""
    
    # Return as system message - this is instructional guidance
    return Message(content, role="system")


@mcp.tool()
async def generate_zine_config_from_style(
    style_name: str,
    format: str,
    image_paths: List[str]
) -> GeneratedZineConfig:
    """
    Generate a zine configuration based on a style.
    
    Creates a configuration template following the style's page mix and layout
    preferences. Distributes provided image paths across appropriate page types.
    
    Args:
        style_name: Style to follow (documentary, minimalist, editorial, artistic)
        format: Page format (e.g., 'A5-portrait')
        image_paths: List of absolute paths to image files
        
    Returns:
        GeneratedZineConfig with complete configuration ready for validation and use
        
    Raises:
        ToolError: If style_name is invalid
    """
    style = STYLE_SPECS.get(style_name.lower())
    if not style:
        available = ', '.join(STYLE_SPECS.keys())
        raise ToolError(f"Unknown style: {style_name}. Available styles: {available}")
    
    # Distribute images based on style preferences
    pages = []
    image_idx = 0
    
    # Calculate target page counts based on page_mix
    total_images = len(image_paths)
    if total_images > 0:
        target_image = int(total_images * style.page_mix.get('image', 0))
        target_image_text = int(total_images * style.page_mix.get('image-text', 0))
        target_grid = int(total_images * style.page_mix.get('grid', 0))
        target_text = max(style.pacing['min_text_pages'], int(total_images * style.page_mix.get('text', 0)))
    else:
        target_image = target_image_text = target_grid = 0
        target_text = style.pacing['min_text_pages']
    
    # Add image pages
    for _ in range(min(target_image, total_images - image_idx)):
        if image_idx < total_images:
            pages.append({
                "type": "image",
                "image": image_paths[image_idx]
            })
            image_idx += 1
    
    # Add image-text pages
    for _ in range(min(target_image_text, total_images - image_idx)):
        if image_idx < total_images:
            pages.append({
                "type": "image-text",
                "image": image_paths[image_idx],
                "text": "[Add text content here]",
                "layout": style.image_rules['portrait_prefers'][0] if style.preferred_format.endswith('portrait') else style.image_rules['landscape_prefers'][0]
            })
            image_idx += 1
    
    # Add grid pages
    images_per_grid = style.grid_defaults['columns'] * 2  # 2 rows
    for _ in range(target_grid):
        grid_images = []
        for _ in range(min(images_per_grid, total_images - image_idx)):
            if image_idx < total_images:
                grid_images.append(image_paths[image_idx])
                image_idx += 1
        if grid_images:
            pages.append({
                "type": "grid",
                "images": grid_images,
                "columns": style.grid_defaults['columns'],
                "gap": style.grid_defaults['gap_mm']
            })
    
    # Add text pages
    for _ in range(target_text):
        pages.append({
            "type": "text",
            "content": "[Add text content here]",
            "align": "left"
        })
    
    # Add cover if style suggests it
    cover = None
    if style.image_rules.get('bleed_cover') and total_images > 0:
        cover = {
            "type": "image",
            "image": image_paths[0]
        }
    
    return GeneratedZineConfig(
        format=format,
        printReady=style.image_rules.get('bleed_cover', False),
        title=f"{style.name.capitalize()} Zine",
        pages=pages,
        cover=cover,
        backCover=None,
        style_name=style.name,
        image_count=total_images
    )


@mcp.prompt()
def preflight_check_guide() -> Message:
    """
    Return a step-by-step guide for preflighting a zine configuration.
    
    Returns:
        Procedural checklist for validating zine configs
    """
    content = """Preflight Checklist for Zine Configuration

1. Validate Configuration Structure
   - Use validate_zine_config tool to check Pydantic validation
   - Verify format is supported (use list_available_formats)
   - Check all required fields are present

2. Check Image Files
   - Use preflight_check tool to verify all image paths exist
   - Ensure all image paths are absolute (not relative)
   - Verify images are within MCP_ROOT directory for security

3. Review Content
   - Check page types match intended layout
   - Verify grid pages have sufficient images
   - Ensure text content is appropriate length

4. Format Selection
   - Choose format appropriate for content (portrait for text-heavy, landscape for image-heavy)
   - Consider print requirements (printReady flag)

5. Run Full Preflight
   - Use preflight_check tool for comprehensive validation
   - Fix all errors before generating
   - Review warnings for potential issues

Once preflight_check returns ready=true, you can safely call create_zine.
"""
    # Return as system message - this is a procedural checklist
    return Message(content, role="system")


@mcp.prompt()
def zine_creation_workflow() -> Message:
    """
    Step-by-step workflow for creating a zine.
    
    Provides guidance on the complete process from discovering images to generating the final PDF.
    """
    content = """Zine Creation Workflow

Follow these steps to create a zine:

1. **Discover Images**
   - Call the list_images tool (from Image Resources MCP) to see available images
   - Note the absolute paths returned in the response

2. **Choose Style** (optional)
   - Use zine_style_guide prompt to understand style characteristics
   - Available styles: documentary, minimalist, editorial, artistic
   - Or use generate_zine_config_from_style tool to get a pre-configured layout

3. **Build Configuration**
   - Create a JSON configuration dict with:
     * format: page format (e.g., "A5-portrait") - use list_available_formats to see options
     * printReady: boolean for print-ready mode (adds bleed and crop marks)
     * title: zine title (required)
     * pages: array of page objects (required)
     * cover: optional cover page object
     * backCover: optional back cover page object
   - Each page needs a "type" field: "text", "image", "image-text", or "grid"
   - Use absolute paths for all images (from list_images tool)

4. **Get Layout Suggestions** (optional)
   - Use suggest_page_layout tool to get recommendations based on style and image count

5. **Validate**
   - Use validate_zine_config tool to check configuration structure
   - Use preflight_check tool to verify configuration AND file existence
   - Fix any errors reported

6. **Generate**
   - Call create_zine tool with the validated configuration
   - Generated PDF will be automatically registered as a file:// resource
   - PDF is saved to the outputs directory (available as a resource)

Remember: Always use absolute paths for images, not relative paths or URIs.
"""
    # Return as system message - this is procedural workflow guidance
    return Message(content, role="system")


@mcp.prompt()
def zine_page_type_examples() -> Message:
    """
    Examples of different page types for zine configuration.
    
    Provides concrete JSON examples that can be used as templates.
    """
    content = """Page Type Examples

Here are examples of each page type for zine configurations:

**Text Page:**
{
  "type": "text",
  "title": "Chapter 1",
  "content": "Your text content here...",
  "align": "left"  // or "center", "right", "justify"
}

**Image Page:**
{
  "type": "image",
  "image": "/absolute/path/to/image.jpg",
  "caption": "Optional caption text"
}

**Image-Text Page:**
{
  "type": "image-text",
  "image": "/absolute/path/to/image.jpg",
  "text": "Text content that appears with the image",
  "layout": "image-top"  // or "image-bottom", "image-left", "image-right"
}

**Grid Page:**
{
  "type": "grid",
  "images": [
    "/absolute/path/to/image1.jpg",
    "/absolute/path/to/image2.jpg",
    "/absolute/path/to/image3.jpg"
  ],
  "columns": 2,
  "gap": 5,  // gap in millimeters
  "captions": ["Caption 1", "Caption 2", "Caption 3"]  // optional, must match images length
}

**Cover:**
{
  "type": "image",  // or "text" or "image-text"
  "image": "/absolute/path/to/cover.jpg",
  "title": "Zine Title",  // if type is "text" or "image-text"
  "subtitle": "Optional subtitle",
  "author": "Author Name"
}

**Back Cover:**
{
  "type": "image",  // or "text" or "blank"
  "image": "/absolute/path/to/back.jpg",
  "content": "Text content"  // if type is "text"
}
"""
    # Return as assistant message - these are reference examples, not instructions
    return Message(content, role="assistant")


@mcp.prompt()
def zine_format_guidance(format_name: str = "A5-portrait") -> Message:
    """
    Guidance on choosing and using zine formats.
    
    Helps understand format characteristics and when to use each format.
    """
    formats_info = {
        "A5-portrait": "Small format (118mm × 180mm), ideal for text-heavy zines or photo essays. Good for personal projects and intimate content.",
        "A5-landscape": "Small landscape format (180mm × 118mm), great for wide images and sequential art.",
        "A4-portrait": "Standard size (170mm × 257mm), good balance of text and images. Professional appearance, suitable for most content.",
        "A4-landscape": "Large landscape format (257mm × 170mm), excellent for image-heavy content and wide layouts.",
        "A6-portrait": "Very small (75mm × 118mm), pocket-sized. Minimalist content works best.",
        "A6-landscape": "Tiny landscape format (118mm × 75mm), minimal content recommended.",
        "Letter-portrait": "US standard size (175mm × 239mm), similar to A4 but slightly different dimensions.",
        "Letter-landscape": "US standard landscape (239mm × 175mm), good for wide layouts."
    }
    
    info = formats_info.get(format_name, "Unknown format. Use list_available_formats tool to see all supported formats.")
    
    is_portrait = format_name.endswith('portrait')
    
    content = f"""Format Guidance: {format_name}

{info}

**When to use {format_name}:**
- Portrait formats are ideal for:
  * Text-heavy content
  * Sequential reading
  * Traditional book-like layouts
  * Content that flows vertically

- Landscape formats are ideal for:
  * Image-heavy content
  * Wide images and panoramas
  * Side-by-side comparisons
  * Content that benefits from horizontal space

**Print-Ready Mode:**
- Set printReady=true for professional printing
- Adds 3mm bleed area and crop marks
- Use markly package for print-ready layouts

**Discovery:**
- Use list_available_formats tool to see all supported formats and their exact dimensions
- Format names are case-sensitive and must match exactly
"""
    # Return as system message - this is instructional guidance on format selection
    return Message(content, role="system")


@mcp.prompt()
def zine_common_patterns() -> str:
    """
    Common patterns and best practices for zine creation.
    
    Provides reusable knowledge about zine layout patterns.
    """
    return """Common Zine Patterns

**Photo Essay Pattern:**
- Start with full-bleed cover image
- Alternate between full-page images and image-text pages
- Use grids sparingly (every 3-4 pages)
- Minimal text, let images tell the story
- Good for: documentary style

**Text-Heavy Pattern:**
- Begin with text-only cover (title, subtitle, author)
- Use image-text pages to break up text blocks
- Keep images smaller, supporting the text
- End with text conclusion
- Good for: literary zines, essays

**Balanced Editorial Pattern:**
- Mix of all page types
- Every 2-3 pages switch type
- Use grids for photo sequences
- Text pages for chapter breaks
- Good for: editorial style, magazines

**Artistic/Experimental Pattern:**
- Embrace varied layouts
- Use grids creatively (3+ columns)
- Mix portrait and landscape orientations
- Less structured, more visual flow
- Good for: artistic style

**Minimalist Pattern:**
- Ample whitespace
- Restrained use of images
- Simple, clean layouts
- Text-first approach
- Good for: minimalist style

**Best Practices:**
- Avoid more than 3-4 consecutive pages of the same type for visual interest
- Use grids to showcase multiple images together
- Image-text pages work well for storytelling
- Text-only pages provide breathing room
- Consider pacing: vary page types throughout
"""


@mcp.prompt()
def zine_troubleshooting_guide() -> str:
    """
    Troubleshooting guide for common zine creation issues.
    
    Helps diagnose and fix common problems during zine creation.
    """
    return """Zine Troubleshooting Guide

**Problem: Images not found**
- Symptom: preflight_check reports missing_files
- Check: All paths must be absolute (start with /)
- Check: Images must be within MCP_ROOT directory
- Solution: Use list_images tool (from Image Resources MCP) to get correct absolute paths
- Solution: Ensure MCP_ROOT environment variable is set correctly

**Problem: Validation errors**
- Symptom: validate_zine_config returns errors
- Check: Page type field is required for each page ("text", "image", "image-text", or "grid")
- Check: Image pages must have "image" field (or "uri" for compatibility)
- Check: Grid pages must have "images" array (or "uris" for compatibility)
- Check: Title field is required and cannot be empty
- Solution: Use validate_zine_config tool to see specific errors
- Solution: Review zine_page_type_examples prompt for correct structure

**Problem: Format not recognized**
- Symptom: "Invalid format" error
- Check: Format name matches exactly (case-sensitive)
- Check: Format includes orientation (e.g., "A5-portrait", not just "A5")
- Solution: Use list_available_formats tool to see valid format names

**Problem: Generation fails**
- Symptom: create_zine returns success=false
- Always run preflight_check before create_zine
- Check: All referenced images exist (use preflight_check)
- Check: Configuration passes validation (use validate_zine_config)
- Check: Format is valid (use list_available_formats)
- Review logs for specific error messages
- Check: Typst compilation errors may appear in logs

**Problem: Path security errors**
- Symptom: "Path is outside MCP_ROOT"
- Check: All image paths must be absolute and within MCP_ROOT
- Check: Paths cannot use ".." to escape root directory
- Solution: Verify MCP_ROOT environment variable
- Solution: Use paths from list_images tool which are guaranteed to be valid

**Best Practice:**
Always follow this sequence: list_images → build config → validate_zine_config → preflight_check → create_zine
"""


@mcp.tool()
async def suggest_page_layout(
    style_name: str,
    image_count: int,
    has_text: bool
) -> PageLayoutSuggestion:
    """
    Suggest page type distribution based on style and content.
    
    Provides structured suggestions for how to distribute pages across different
    page types based on the specified style and available content.
    
    Args:
        style_name: Style to follow (documentary, minimalist, editorial, artistic)
        image_count: Number of images available
        has_text: Whether text content is available
        
    Returns:
        PageLayoutSuggestion with structured recommendations
        
    Raises:
        ToolError: If style_name is invalid
    """
    style = STYLE_SPECS.get(style_name.lower())
    if not style:
        available = ', '.join(STYLE_SPECS.keys())
        raise ToolError(f"Unknown style: {style_name}. Available styles: {available}")
    
    # Calculate suggested distribution
    if image_count > 0:
        suggested_image = int(image_count * style.page_mix.get('image', 0))
        suggested_image_text = int(image_count * style.page_mix.get('image-text', 0))
        suggested_grid = int(image_count * style.page_mix.get('grid', 0))
    else:
        suggested_image = suggested_image_text = suggested_grid = 0
    
    suggested_text = style.pacing['min_text_pages'] if has_text else 0
    
    # Build recommendations list
    recommendations = []
    if suggested_image > 0:
        recommendations.append(f"{suggested_image} image-only pages")
    if suggested_image_text > 0:
        recommendations.append(f"{suggested_image_text} image-text pages")
    if suggested_grid > 0:
        recommendations.append(f"{suggested_grid} grid pages ({style.grid_defaults['columns']} columns)")
    if suggested_text > 0:
        recommendations.append(f"{suggested_text} text-only pages (minimum required)")
    recommendations.append(f"Avoid more than {style.pacing['max_same_type_run']} consecutive pages of the same type")
    
    return PageLayoutSuggestion(
        style_name=style.name,
        image_count=image_count,
        has_text=has_text,
        suggested_image_pages=suggested_image,
        suggested_image_text_pages=suggested_image_text,
        suggested_grid_pages=suggested_grid,
        suggested_text_pages=suggested_text,
        grid_columns=style.grid_defaults['columns'],
        grid_gap_mm=style.grid_defaults['gap_mm'],
        pacing_max_same_type=style.pacing['max_same_type_run'],
        recommendations=recommendations
    )


def print_mcp_config():
    """Print ready-to-paste MCP client configuration JSON."""
    server_path = str(SERVER_DIR / "server.py")
    config = {
        "mcpServers": {
            "typst-zine-server": {
                "command": "python3",
                "args": [server_path],
                "env": {
                    "MCP_ROOT": str(MCP_ROOT),
                    "LOG_LEVEL": os.getenv("LOG_LEVEL", "INFO"),
                    "MASK_ERROR_DETAILS": os.getenv("MASK_ERROR_DETAILS", "false")
                }
            }
        }
    }
    print(json.dumps(config, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Typst Zine MCP Server")
    parser.add_argument(
        "--print-config",
        action="store_true",
        help="Print ready-to-paste MCP client configuration JSON and exit"
    )
    args = parser.parse_args()
    
    if args.print_config:
        print_mcp_config()
        sys.exit(0)
    
    try:
        logger.info("=" * 60)
        logger.info("Typst Zine MCP server starting...")
        logger.info("Available tools:")
        logger.info("  - create_zine: generate print-ready zines from JSON config")
        logger.info("  - validate_zine_config: validate configuration structure")
        logger.info("  - list_available_formats: discover supported formats")
        logger.info("  - preflight_check: comprehensive validation and file checks")
        logger.info("  - generate_zine_config_from_style: generate config from style (tool)")
        logger.info("  - suggest_page_layout: get structured layout suggestions (tool)")
        logger.info("Available prompts:")
        logger.info("  - zine_style_guide: get style recommendations")
        logger.info("  - zine_creation_workflow: step-by-step workflow guide")
        logger.info("  - zine_page_type_examples: JSON examples for page types")
        logger.info("  - zine_format_guidance: format selection guidance")
        logger.info("  - zine_common_patterns: common layout patterns")
        logger.info("  - zine_troubleshooting_guide: troubleshooting guide")
        logger.info("  - preflight_check_guide: validation checklist")
        logger.info(f"Output directory: {OUTPUT_DIR}")
        logger.info(f"Log file: {log_file}")
        logger.info("")
        logger.info("All components initialized; starting MCP server...")
        logger.info("Launching MCP server...")
        
        # Run the server
        mcp.run()
    except KeyboardInterrupt:
        logger.info("Received interrupt signal; shutting down server...")
        logger.info("Server stopped")
    except Exception as e:
        logger.error(f"Failed to start server: {e}")
        logger.error(f"Traceback: {traceback.format_exc()}")
        logger.error(f"See log file for details: {log_file}")
        sys.exit(1)
