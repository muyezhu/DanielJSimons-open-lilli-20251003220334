import pytest
from unittest.mock import Mock
from open_lilli.accessibility import (
    get_luminance,
    get_contrast_ratio,
    check_wcag_aa_contrast,
    hex_to_rgb,
    order_shapes_by_position,
)

# Test cases for luminance and contrast from WCAG examples
# https://www.w3.org/WAI/WCAG21/Techniques/general/G17.html

def test_get_luminance():
    # White
    assert get_luminance(255, 255, 255) == pytest.approx(1.0)
    # Black
    assert get_luminance(0, 0, 0) == pytest.approx(0.0)
    # Red
    assert get_luminance(255, 0, 0) == pytest.approx(0.2126, abs=1e-4)
    # Green
    assert get_luminance(0, 255, 0) == pytest.approx(0.7152, abs=1e-4)
    # Blue
    assert get_luminance(0, 0, 255) == pytest.approx(0.0722, abs=1e-4)
    # Grey
    assert get_luminance(128, 128, 128) == pytest.approx(0.21586, abs=1e-5)

def test_get_contrast_ratio():
    # White on Black
    assert get_contrast_ratio((255, 255, 255), (0, 0, 0)) == pytest.approx(21.0)
    # Black on White
    assert get_contrast_ratio((0, 0, 0), (255, 255, 255)) == pytest.approx(21.0)
    # Red on White
    assert get_contrast_ratio((255, 0, 0), (255, 255, 255)) == pytest.approx(3.998, abs=1e-3)
    # A good contrast example
    assert get_contrast_ratio((0, 0, 0), (119, 119, 119)) == pytest.approx(4.69, abs=0.01)

def test_check_wcag_aa_contrast():
    # Normal text (>= 4.5)
    assert check_wcag_aa_contrast((0, 0, 0), (117, 117, 117)) is True # Ratio ~4.54
    assert check_wcag_aa_contrast((0, 0, 0), (116, 116, 116)) is False # Ratio ~4.48

    # Large text (>= 3.0)
    assert check_wcag_aa_contrast((0, 0, 0), (88, 88, 88), is_large_text=True) is True # Ratio ~3.05
    assert check_wcag_aa_contrast((0, 0, 0), (87, 87, 87), is_large_text=True) is False # Ratio ~2.99

def test_hex_to_rgb():
    assert hex_to_rgb("#FFFFFF") == (255, 255, 255)
    assert hex_to_rgb("#000000") == (0, 0, 0)
    assert hex_to_rgb("ff0000") == (255, 0, 0)
    
    with pytest.raises(ValueError):
        hex_to_rgb("12345") # Too short
    with pytest.raises(ValueError):
        hex_to_rgb("#12345G") # Invalid char

def test_order_shapes_by_position():
    # Create mock shapes with a 'top' attribute
    shape1 = Mock()
    shape1.top = 100
    shape1.name = "Shape 1"

    shape2 = Mock()
    shape2.top = 50
    shape2.name = "Shape 2"
    
    shape3 = Mock()
    shape3.top = 200
    shape3.name = "Shape 3"

    shapes = [shape1, shape2, shape3]
    
    sorted_shapes = order_shapes_by_position(shapes)
    
    assert len(sorted_shapes) == 3
    assert sorted_shapes[0].name == "Shape 2"
    assert sorted_shapes[1].name == "Shape 1"
    assert sorted_shapes[2].name == "Shape 3"

def test_order_shapes_with_missing_top_attribute():
    # Test that shapes without a 'top' attribute are sorted to the end
    shape1 = Mock()
    shape1.top = 100
    shape1.name = "Shape 1"
    
    shape2 = Mock()
    # No 'top' attribute
    del shape2.top
    shape2.name = "Shape 2 (no top)"
    
    shapes = [shape1, shape2]
    
    sorted_shapes = order_shapes_by_position(shapes)
    
    assert len(sorted_shapes) == 2
    assert sorted_shapes[0].name == "Shape 1"
    assert sorted_shapes[1].name == "Shape 2 (no top)"