"""
Format specifications for different paper sizes
All dimensions in millimeters (mm)
Ported from TypeScript to Python
"""

# Standard format configurations (using dicts for simplicity)
FORMATS = {
    # A5 formats (148 x 210 mm)
    'A5-portrait': {
        'content_width': 118,
        'content_height': 180,
        'bleed': 3,
        'stock_width': 154,      # 118 + (3*2) + (15*2) = 154mm
        'stock_height': 216,     # 180 + (3*2) + (15*2) = 216mm
        'margin_width': 15,
        'margin_height': 15
    },
    'A5-landscape': {
        'content_width': 180,
        'content_height': 118,
        'bleed': 3,
        'stock_width': 216,
        'stock_height': 154,
        'margin_width': 15,
        'margin_height': 15
    },

    # A4 formats (210 x 297 mm)
    'A4-portrait': {
        'content_width': 170,
        'content_height': 257,
        'bleed': 3,
        'stock_width': 216,      # 170 + (3*2) + (20*2) = 216mm
        'stock_height': 303,     # 257 + (3*2) + (20*2) = 303mm
        'margin_width': 20,
        'margin_height': 20
    },
    'A4-landscape': {
        'content_width': 257,
        'content_height': 170,
        'bleed': 3,
        'stock_width': 303,
        'stock_height': 216,
        'margin_width': 20,
        'margin_height': 20
    },

    # A6 formats (105 x 148 mm) - small zines
    'A6-portrait': {
        'content_width': 75,
        'content_height': 118,
        'bleed': 3,
        'stock_width': 111,      # 75 + (3*2) + (15*2) = 111mm
        'stock_height': 154,     # 118 + (3*2) + (15*2) = 154mm
        'margin_width': 15,
        'margin_height': 15
    },
    'A6-landscape': {
        'content_width': 118,
        'content_height': 75,
        'bleed': 3,
        'stock_width': 154,
        'stock_height': 111,
        'margin_width': 15,
        'margin_height': 15
    },

    # Letter formats (8.5 x 11 inches = 215.9 x 279.4 mm)
    'Letter-portrait': {
        'content_width': 175,
        'content_height': 239,
        'bleed': 3,
        'stock_width': 221,      # 175 + (3*2) + (20*2) = 221mm
        'stock_height': 285,     # 239 + (3*2) + (20*2) = 285mm
        'margin_width': 20,
        'margin_height': 20
    },
    'Letter-landscape': {
        'content_width': 239,
        'content_height': 175,
        'bleed': 3,
        'stock_width': 285,
        'stock_height': 221,
        'margin_width': 20,
        'margin_height': 20
    }
}


def get_format_spec(format_name: str) -> dict:
    """
    Get format specification by name
    
    Args:
        format_name: Format string (e.g., "A5-portrait")
    
    Returns:
        Dict with format specifications
    
    Raises:
        ValueError: If format not found
    """
    if format_name not in FORMATS:
        available = ', '.join(FORMATS.keys())
        raise ValueError(
            f'Unknown format: "{format_name}". Available formats: {available}'
        )
    return FORMATS[format_name]


def is_valid_format(format_name: str) -> bool:
    """
    Check if a format is valid
    
    Args:
        format_name: Format string
    
    Returns:
        True if format exists
    """
    return format_name in FORMATS


def get_available_formats() -> list:
    """
    Get list of all available formats
    
    Returns:
        List of format names
    """
    return list(FORMATS.keys())
