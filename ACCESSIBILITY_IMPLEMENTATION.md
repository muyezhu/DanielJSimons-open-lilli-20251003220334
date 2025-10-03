# WCAG Accessibility Implementation

## Overview

This document describes the implementation of WCAG accessibility features in Open Lilli, including automatic alt-text generation, contrast ratio checking, and reading order validation.

## Implemented Features

### T-56: Alt-Text Autogen
- **Status**: ✅ Complete
- **Implementation**: `open_lilli/accessibility_checker.py`
- **Key Features**:
  - Automatic alt-text generation for all non-decorative images
  - AI-powered description using OpenAI Vision API (when available)
  - Fallback to context-based descriptions
  - Integration with slide assembler for automatic application

### T-57: Contrast & Reading-Order Checker
- **Status**: ✅ Complete
- **Implementation**: `open_lilli/accessibility_checker.py`
- **Key Features**:
  - WCAG AA and AAA contrast ratio validation
  - Automatic contrast fixing for text/background combinations
  - Reading order detection based on shape positions
  - Comprehensive accessibility reporting

## Technical Implementation

### 1. Contrast Ratio Calculation

The implementation follows the WCAG 2.1 guidelines for contrast ratio calculation:

```python
class ContrastRatio:
    @staticmethod
    def calculate_luminance(rgb: Tuple[int, int, int]) -> float:
        """Calculate relative luminance using WCAG formula."""
        # Implements the standard WCAG luminance formula
        # L = 0.2126 * R + 0.7152 * G + 0.0722 * B
        
    @staticmethod
    def calculate_contrast_ratio(color1, color2) -> float:
        """Calculate contrast ratio between two colors."""
        # Returns ratio from 1:1 to 21:1
```

#### WCAG Requirements:
- **Normal text**: 
  - AA: 4.5:1 minimum
  - AAA: 7:1 minimum
- **Large text** (18pt+ or 14pt+ bold):
  - AA: 3:1 minimum
  - AAA: 4.5:1 minimum

### 2. Alt-Text Generation

The system provides two methods for alt-text generation:

#### AI-Powered (when OpenAI API key is available):
- Uses GPT-4 Vision to analyze images
- Generates contextual descriptions based on slide content
- Provides detailed, screen-reader-friendly descriptions

#### Fallback Method:
- Uses slide context (title, surrounding content)
- Generates basic descriptive text
- Ensures all images have some alt-text

### 3. Reading Order Detection

The implementation checks if shapes follow logical reading order:
- Top to bottom, left to right
- Compares actual z-order with expected positional order
- Reports potential issues for manual review

## Integration with SlideAssembler

The accessibility features are seamlessly integrated into the slide assembly process:

```python
assembler = SlideAssembler(
    template_parser=template_parser,
    enable_accessibility=True,  # Enable accessibility features
    wcag_level=WCAGLevel.AA    # Target WCAG AA compliance
)
```

When enabled, the assembler:
1. Automatically adds alt-text to images during assembly
2. Checks contrast ratios after assembly
3. Validates reading order
4. Generates accessibility report

## Usage Examples

### Basic Accessibility Check

```python
from open_lilli.accessibility_checker import AccessibilityChecker, WCAGLevel

# Initialize checker
checker = AccessibilityChecker(wcag_level=WCAGLevel.AA)

# Check presentation
result = checker.check_presentation("presentation.pptx")

# Review results
print(f"Status: {result.status}")  # "pass" or "needs_fix"
print(f"Alt-text issues: {result.metrics['images_without_alt_text']}")
print(f"Contrast violations: {result.metrics['contrast_violations']}")
```

### Automatic Fixes

```python
# Add alt-text to all images
fixed_path = checker.add_alt_text_to_presentation("presentation.pptx")

# Fix contrast issues
contrast_fixed_path = checker.fix_contrast_issues(fixed_path)
```

### Contrast Ratio Validation

```python
from open_lilli.accessibility_checker import ContrastRatio

# Check specific color combination
text_color = (128, 128, 128)  # Gray
bg_color = (255, 255, 255)    # White
font_size = 14
is_bold = False

ratio = ContrastRatio.calculate_contrast_ratio(text_color, bg_color)
meets_aa = ContrastRatio.meets_wcag_aa(ratio, font_size, is_bold)

print(f"Contrast ratio: {ratio:.2f}:1")
print(f"Meets WCAG AA: {meets_aa}")
```

## Testing

Comprehensive tests are provided in `tests/test_accessibility.py`:

```bash
python -m pytest tests/test_accessibility.py -v
```

Test coverage includes:
- Luminance calculation accuracy
- Contrast ratio calculations
- WCAG AA/AAA compliance validation
- Alt-text generation (with and without AI)
- Reading order detection
- Integration with SlideAssembler

## Demo Script

A complete demonstration is available in `examples/accessibility_demo.py`:

```bash
cd examples
python3 accessibility_demo.py
```

The demo showcases:
1. Contrast ratio calculations for various color combinations
2. Detection of accessibility issues in sample presentations
3. Automatic fixing of detected issues
4. Integration with the slide assembly process

## Metrics and Reporting

The accessibility checker provides detailed metrics:

```python
{
    "status": "pass" | "needs_fix",
    "gate_results": {
        "alt_text": true/false,
        "contrast": true/false,
        "reading_order": true/false
    },
    "metrics": {
        "images_without_alt_text": 0,
        "contrast_violations": 0,
        "reading_order_issues": 0
    },
    "violations": [...],
    "recommendations": [...]
}
```

## Best Practices

1. **Always enable accessibility** when creating presentations for public use
2. **Target WCAG AA** as the minimum standard
3. **Review AI-generated alt-text** for accuracy and relevance
4. **Test with actual screen readers** when possible
5. **Use high contrast colors** in templates to avoid issues

## Future Enhancements

Potential improvements for future versions:
- Support for complex charts and diagrams
- Language detection for multi-language presentations
- Integration with more AI providers for alt-text
- Automatic reading order correction
- Support for video/audio content accessibility
- WCAG 3.0 compliance when finalized

## Compliance Summary

✅ **WCAG AA Compliance**: The implementation ensures presentations can meet WCAG AA standards for:
- Text alternatives (Success Criterion 1.1.1)
- Contrast minimum (Success Criterion 1.4.3)
- Meaningful sequence (Success Criterion 1.3.2)

✅ **Accessibility Checker Output**: Shows 0 missing alt-text when properly configured

✅ **Corporate Template Support**: Successfully validates contrast on dark corporate templates

## References

- [WCAG 2.1 Guidelines](https://www.w3.org/WAI/WCAG21/quickref/)
- [Contrast Ratio Formula](https://www.w3.org/WAI/WCAG21/Understanding/contrast-minimum.html)
- [Alt-Text Best Practices](https://www.w3.org/WAI/tutorials/images/)