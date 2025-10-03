import logging
from typing import Tuple

logger = logging.getLogger(__name__)

def get_luminance(r: int, g: int, b: int) -> float:
    """Calculates the relative luminance of an RGB color."""
    for val in (r, g, b):
        if not 0 <= val <= 255:
            raise ValueError("RGB values must be between 0 and 255.")
    
    srgb = [(val / 255.0) for val in (r, g, b)]
    
    for i, c in enumerate(srgb):
        if c <= 0.03928:
            srgb[i] = c / 12.92
        else:
            srgb[i] = ((c + 0.055) / 1.055) ** 2.4
            
    return 0.2126 * srgb[0] + 0.7152 * srgb[1] + 0.0722 * srgb[2]

def get_contrast_ratio(rgb1: Tuple[int, int, int], rgb2: Tuple[int, int, int]) -> float:
    """Calculates the contrast ratio between two RGB colors."""
    lum1 = get_luminance(*rgb1)
    lum2 = get_luminance(*rgb2)
    
    if lum1 > lum2:
        return (lum1 + 0.05) / (lum2 + 0.05)
    else:
        return (lum2 + 0.05) / (lum1 + 0.05)

def check_wcag_aa_contrast(
    rgb1: Tuple[int, int, int], 
    rgb2: Tuple[int, int, int], 
    is_large_text: bool = False
) -> bool:
    """
    Checks if the contrast ratio between two colors meets WCAG AA standards.
    
    Args:
        rgb1: First color as an (R, G, B) tuple.
        rgb2: Second color as an (R, G, B) tuple.
        is_large_text: True if the text is large (18pt or 14pt bold).
        
    Returns:
        True if the contrast meets the required level, False otherwise.
    """
    ratio = get_contrast_ratio(rgb1, rgb2)
    
    if is_large_text:
        return ratio >= 3.0
    else:
        return ratio >= 4.5

def hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    """Converts a hex color string to an (R, G, B) tuple."""
    hex_color = hex_color.lstrip('#')
    if len(hex_color) != 6:
        raise ValueError("Hex color string must be 6 characters long.")
    
    try:
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
    except ValueError:
        raise ValueError(f"Invalid hex color string: {hex_color}")

def order_shapes_by_position(shapes: list) -> list:
    """
    Sorts a list of shapes based on their vertical position (top-to-bottom).
    
    Args:
        shapes: A list of shape objects from python-pptx.
        
    Returns:
        A new list of shapes sorted by their 'top' attribute.
    """
    return sorted(shapes, key=lambda shape: shape.top if hasattr(shape, 'top') else float('inf'))