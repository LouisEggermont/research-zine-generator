"""
Type definitions for JSON-based Typst zine generation
Converted to Pydantic BaseModel for FastMCP auto-generated JSON Schemas
"""

from typing import List, Optional, Literal, Union, Dict, Any
from pydantic import BaseModel, Field
from pydantic.types import PositiveFloat, NonNegativeFloat


class FormatSpec(BaseModel):
    """Format specifications for page dimensions"""
    content_width: PositiveFloat = Field(..., description="Content width in millimeters")
    content_height: PositiveFloat = Field(..., description="Content height in millimeters")
    bleed: NonNegativeFloat = Field(..., description="Bleed area in millimeters")
    stock_width: PositiveFloat = Field(..., description="Stock paper width in millimeters (calculated)")
    stock_height: PositiveFloat = Field(..., description="Stock paper height in millimeters (calculated)")
    margin_width: NonNegativeFloat = Field(..., description="Horizontal margin width in millimeters")
    margin_height: NonNegativeFloat = Field(..., description="Vertical margin height in millimeters")


class StyleSpec(BaseModel):
    """Style specification for zine generation with layout preferences"""
    name: str = Field(..., description="Name of the style (e.g., 'documentary', 'minimalist')")
    description: str = Field(..., description="Human-readable description of the style")
    preferred_format: str = Field(..., description="Preferred page format (e.g., 'A5-portrait')")
    caption_tone: str = Field(..., description="Tone for captions (e.g., 'documentary', 'artistic')")
    page_mix: Dict[str, float] = Field(
        ...,
        description="Ratio/weight distribution for page types (e.g., {'image': 0.4, 'image-text': 0.4, 'grid': 0.15, 'text': 0.05})"
    )
    image_rules: Dict[str, Any] = Field(
        ...,
        description="Rules for image handling (bleed_cover, default_image_size, landscape_prefers, portrait_prefers)"
    )
    grid_defaults: Dict[str, Any] = Field(
        ...,
        description="Default settings for grid pages (columns, gap_mm)"
    )
    pacing: Dict[str, int] = Field(
        ...,
        description="Pacing constraints (max_same_type_run, min_text_pages)"
    )


class CoverConfig(BaseModel):
    """Cover page configuration"""
    type: Literal['image', 'text', 'image-text'] = Field(
        ...,
        description="Cover type: 'image' for full-page image, 'text' for text-only, 'image-text' for combined"
    )
    title: Optional[str] = Field(None, description="Cover title text")
    subtitle: Optional[str] = Field(None, description="Cover subtitle text")
    author: Optional[str] = Field(None, description="Author name to display on cover")
    image: Optional[str] = Field(None, description="Absolute path to cover image file or URL")
    uri: Optional[str] = Field(None, description="Alternative field name for image path (for backward compatibility)")
    background_color: Optional[str] = Field(None, description="Background color (CSS color value)")


class BackCoverConfig(BaseModel):
    """Back cover page configuration"""
    type: Literal['text', 'image', 'blank'] = Field(
        ...,
        description="Back cover type: 'text' for text content, 'image' for full-page image, 'blank' for empty page"
    )
    content: Optional[str] = Field(None, description="Text content for text-type back cover")
    image: Optional[str] = Field(None, description="Absolute path to back cover image file or URL")
    uri: Optional[str] = Field(None, description="Alternative field name for image path")
    background_color: Optional[str] = Field(None, description="Background color (CSS color value)")


class TextPageConfig(BaseModel):
    """Text-only page configuration"""
    type: Literal['text'] = Field('text', description="Page type identifier")
    content: str = Field(..., description="Main text content for the page")
    title: Optional[str] = Field(None, description="Optional page title")
    align: Optional[Literal['left', 'center', 'right', 'justify']] = Field(
        'left',
        description="Text alignment: 'left', 'center', 'right', or 'justify'"
    )


class ImagePageConfig(BaseModel):
    """Full-page image configuration"""
    type: Literal['image'] = Field('image', description="Page type identifier")
    image: str = Field(..., description="Absolute path to image file or URL")
    uri: Optional[str] = Field(None, description="Alternative field name for image path (backward compatibility)")
    caption: Optional[str] = Field(None, description="Optional caption text below the image")
    fit: Optional[Literal['cover', 'contain', 'stretch']] = Field(
        None,
        description="Image fitting mode: 'cover' fills page, 'contain' fits within page, 'stretch' distorts to fill"
    )


class ImageTextPageConfig(BaseModel):
    """Image and text combined page configuration"""
    type: Literal['image-text'] = Field('image-text', description="Page type identifier")
    image: str = Field(..., description="Absolute path to image file or URL")
    uri: Optional[str] = Field(None, description="Alternative field name for image path")
    text: str = Field(..., description="Text content to display alongside the image")
    layout: Optional[Literal['image-top', 'image-bottom', 'image-left', 'image-right']] = Field(
        'image-top',
        description="Layout arrangement: image position relative to text"
    )
    image_size: Optional[Literal['small', 'medium', 'large']] = Field(
        None,
        description="Relative image size within the layout"
    )


class GridPageConfig(BaseModel):
    """Grid layout page with multiple images"""
    type: Literal['grid'] = Field('grid', description="Page type identifier")
    images: List[str] = Field(default_factory=list, description="List of absolute paths to image files or URLs")
    uris: Optional[List[str]] = Field(None, description="Alternative field name for images list (backward compatibility)")
    columns: Optional[int] = Field(2, description="Number of columns in the grid", ge=1, le=6)
    gap: Optional[float] = Field(5.0, description="Gap between grid items in millimeters", ge=0)
    captions: Optional[List[str]] = Field(None, description="Optional captions for each image (must match images length)")


# Union type for all page configs (for type hints)
PageConfig = Union[TextPageConfig, ImagePageConfig, ImageTextPageConfig, GridPageConfig]


class ZineConfigInput(BaseModel):
    """Main zine configuration input with validation"""
    format: str = Field(
        ...,
        description="Page format (e.g., 'A5-portrait', 'A4-landscape', 'A6-portrait')"
    )
    printReady: bool = Field(
        False,
        description="Enable print-ready mode with bleed and crop marks (requires markly package)"
    )
    title: str = Field(..., description="Zine title", min_length=1)
    pages: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="List of page configurations. Each page is a dict with 'type' field and type-specific fields"
    )
    cover: Optional[Dict[str, Any]] = Field(
        None,
        description="Optional cover page configuration (dict with 'type' and type-specific fields)"
    )
    backCover: Optional[Dict[str, Any]] = Field(
        None,
        description="Optional back cover page configuration (dict with 'type' and type-specific fields)"
    )
    # Future-proofing fields
    version: Optional[str] = Field(
        None,
        description="Schema version identifier for future extensibility (e.g., '1.0')"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Optional metadata dictionary for custom extensions"
    )


class ZineGenerationResult(BaseModel):
    """Result returned from zine generation"""
    success: bool = Field(..., description="Whether generation succeeded")
    pdf_path: Optional[str] = Field(None, description="Absolute path to generated PDF file")
    typ_path: Optional[str] = Field(None, description="Absolute path to generated Typst source file")
    size_kb: Optional[int] = Field(None, description="PDF file size in kilobytes")
    pages: Optional[int] = Field(None, description="Number of pages in the generated zine")
    error: Optional[str] = Field(None, description="Error message if generation failed")
    error_type: Optional[str] = Field(None, description="Type of error if generation failed")


class ValidationResult(BaseModel):
    """Result from configuration validation"""
    valid: bool = Field(..., description="Whether the configuration is valid")
    errors: List[str] = Field(default_factory=list, description="List of validation error messages")
    warnings: List[str] = Field(default_factory=list, description="List of validation warnings")
    format_valid: bool = Field(..., description="Whether the specified format is supported")
    format_description: Optional[str] = Field(None, description="Description of the format if valid")


class PreflightResult(BaseModel):
    """Result from preflight check (validation + file existence)"""
    ready: bool = Field(..., description="Whether the zine is ready to generate")
    valid: bool = Field(..., description="Whether the configuration is valid")
    errors: List[str] = Field(default_factory=list, description="List of errors preventing generation")
    warnings: List[str] = Field(default_factory=list, description="List of warnings")
    missing_files: List[str] = Field(default_factory=list, description="List of image files that don't exist")
    found_files: int = Field(..., description="Number of image files that exist")
    total_images: int = Field(..., description="Total number of images referenced in config")


class FormatInfo(BaseModel):
    """Information about a single page format"""
    format_name: str = Field(..., description="Format identifier (e.g., 'A5-portrait')")
    content_width_mm: PositiveFloat = Field(..., description="Content width in millimeters")
    content_height_mm: PositiveFloat = Field(..., description="Content height in millimeters")
    bleed_mm: NonNegativeFloat = Field(..., description="Bleed area in millimeters")
    description: str = Field(..., description="Human-readable format description")


class FormatCatalog(BaseModel):
    """Catalog of all available page formats"""
    formats: Dict[str, FormatInfo] = Field(..., description="Dictionary of format names to format information")
    count: int = Field(..., description="Total number of available formats", ge=0)
    supported_formats: List[str] = Field(..., description="List of supported format names")


class PageLayoutSuggestion(BaseModel):
    """Suggested page layout distribution based on style and content"""
    style_name: str = Field(..., description="Style that suggestions are based on")
    image_count: int = Field(..., description="Number of images considered", ge=0)
    has_text: bool = Field(..., description="Whether text content is available")
    suggested_image_pages: int = Field(..., description="Suggested number of image-only pages", ge=0)
    suggested_image_text_pages: int = Field(..., description="Suggested number of image-text pages", ge=0)
    suggested_grid_pages: int = Field(..., description="Suggested number of grid pages", ge=0)
    suggested_text_pages: int = Field(..., description="Suggested minimum number of text-only pages", ge=0)
    grid_columns: int = Field(..., description="Recommended grid columns", ge=1, le=6)
    grid_gap_mm: float = Field(..., description="Recommended grid gap in millimeters", ge=0)
    pacing_max_same_type: int = Field(..., description="Maximum consecutive pages of same type", ge=1)
    recommendations: List[str] = Field(default_factory=list, description="Additional layout recommendations")


class GeneratedZineConfig(BaseModel):
    """Generated zine configuration from style"""
    format: str = Field(..., description="Page format used")
    printReady: bool = Field(..., description="Whether print-ready mode is enabled")
    title: str = Field(..., description="Suggested zine title")
    pages: List[Dict[str, Any]] = Field(..., description="List of page configurations")
    cover: Optional[Dict[str, Any]] = Field(None, description="Optional cover page configuration")
    backCover: Optional[Dict[str, Any]] = Field(None, description="Optional back cover configuration")
    style_name: str = Field(..., description="Style that was used to generate this config")
    image_count: int = Field(..., description="Number of images distributed", ge=0)


# Legacy types for backward compatibility (if needed elsewhere in codebase)
ZineConfig = ZineConfigInput  # Alias for backward compatibility
GeneratedOutput = ZineGenerationResult  # Alias for backward compatibility
