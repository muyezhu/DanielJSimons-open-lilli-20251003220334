"""WCAG accessibility checker for PowerPoint presentations."""

import logging
import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from enum import Enum

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.util import Inches, Pt

from .models import QualityGateResult

logger = logging.getLogger(__name__)


class WCAGLevel(Enum):
    """WCAG compliance levels."""
    AA = "AA"
    AAA = "AAA"


class ContrastRatio:
    """Calculate and validate contrast ratios according to WCAG standards."""
    
    @staticmethod
    def calculate_luminance(rgb: Tuple[int, int, int]) -> float:
        """
        Calculate relative luminance of a color according to WCAG formula.
        
        Args:
            rgb: RGB tuple (values 0-255)
            
        Returns:
            Relative luminance (0.0 to 1.0)
        """
        def adjust_channel(channel: int) -> float:
            c = channel / 255.0
            if c <= 0.03928:
                return c / 12.92
            else:
                return math.pow((c + 0.055) / 1.055, 2.4)
        
        r, g, b = rgb
        r_adj = adjust_channel(r)
        g_adj = adjust_channel(g)
        b_adj = adjust_channel(b)
        
        # WCAG luminance formula
        return 0.2126 * r_adj + 0.7152 * g_adj + 0.0722 * b_adj
    
    @staticmethod
    def calculate_contrast_ratio(color1: Tuple[int, int, int], 
                                color2: Tuple[int, int, int]) -> float:
        """
        Calculate contrast ratio between two colors.
        
        Args:
            color1: First RGB color tuple
            color2: Second RGB color tuple
            
        Returns:
            Contrast ratio (1.0 to 21.0)
        """
        lum1 = ContrastRatio.calculate_luminance(color1)
        lum2 = ContrastRatio.calculate_luminance(color2)
        
        # Ensure lighter color is in numerator
        lighter = max(lum1, lum2)
        darker = min(lum1, lum2)
        
        # Add 0.05 to both according to WCAG formula
        return (lighter + 0.05) / (darker + 0.05)
    
    @staticmethod
    def meets_wcag_aa(contrast_ratio: float, font_size_pt: float, is_bold: bool = False) -> bool:
        """
        Check if contrast ratio meets WCAG AA standards.
        
        Args:
            contrast_ratio: Calculated contrast ratio
            font_size_pt: Font size in points
            is_bold: Whether text is bold
            
        Returns:
            True if meets WCAG AA standards
        """
        # Large text: 18pt+ or 14pt+ bold
        is_large_text = (font_size_pt >= 18) or (font_size_pt >= 14 and is_bold)
        
        # WCAG AA requirements
        if is_large_text:
            return contrast_ratio >= 3.0
        else:
            return contrast_ratio >= 4.5
    
    @staticmethod
    def meets_wcag_aaa(contrast_ratio: float, font_size_pt: float, is_bold: bool = False) -> bool:
        """
        Check if contrast ratio meets WCAG AAA standards.
        
        Args:
            contrast_ratio: Calculated contrast ratio
            font_size_pt: Font size in points
            is_bold: Whether text is bold
            
        Returns:
            True if meets WCAG AAA standards
        """
        # Large text: 18pt+ or 14pt+ bold
        is_large_text = (font_size_pt >= 18) or (font_size_pt >= 14 and is_bold)
        
        # WCAG AAA requirements
        if is_large_text:
            return contrast_ratio >= 4.5
        else:
            return contrast_ratio >= 7.0


class AccessibilityChecker:
    """Check and improve accessibility of PowerPoint presentations."""
    
    def __init__(self, wcag_level: WCAGLevel = WCAGLevel.AA):
        """
        Initialize accessibility checker.
        
        Args:
            wcag_level: Target WCAG compliance level
        """
        self.wcag_level = wcag_level
        self.openai_client = None
        self._init_openai()
    
    def _init_openai(self):
        """Initialize OpenAI client for alt-text generation."""
        try:
            import openai
            import os
            
            api_key = os.environ.get("OPENAI_API_KEY")
            if api_key:
                self.openai_client = openai.OpenAI(api_key=api_key)
                logger.info("OpenAI client initialized for alt-text generation")
            else:
                logger.warning("OPENAI_API_KEY not found. Alt-text generation will use fallback method.")
        except ImportError:
            logger.warning("OpenAI library not installed. Alt-text generation will use fallback method.")
        except Exception as e:
            logger.error(f"Failed to initialize OpenAI client: {e}")
    
    def check_presentation(self, pptx_path: Path) -> QualityGateResult:
        """
        Perform comprehensive accessibility check on a presentation.
        
        Args:
            pptx_path: Path to PowerPoint file
            
        Returns:
            QualityGateResult with accessibility findings
        """
        logger.info(f"Starting accessibility check for {pptx_path}")
        
        prs = Presentation(str(pptx_path))
        
        result = QualityGateResult(
            status="pass",
            gate_results={},
            violations=[],
            recommendations=[],
            metrics={}
        )
        
        # Check each accessibility aspect
        alt_text_result = self._check_alt_text(prs)
        contrast_result = self._check_contrast(prs)
        reading_order_result = self._check_reading_order(prs)
        
        # Aggregate results
        result.gate_results["alt_text"] = alt_text_result["passed"]
        result.gate_results["contrast"] = contrast_result["passed"]
        result.gate_results["reading_order"] = reading_order_result["passed"]
        
        result.violations.extend(alt_text_result.get("violations", []))
        result.violations.extend(contrast_result.get("violations", []))
        result.violations.extend(reading_order_result.get("violations", []))
        
        result.recommendations.extend(alt_text_result.get("recommendations", []))
        result.recommendations.extend(contrast_result.get("recommendations", []))
        result.recommendations.extend(reading_order_result.get("recommendations", []))
        
        # Update metrics
        result.metrics["images_without_alt_text"] = alt_text_result.get("missing_count", 0)
        result.metrics["contrast_violations"] = contrast_result.get("violation_count", 0)
        result.metrics["reading_order_issues"] = reading_order_result.get("issue_count", 0)
        
        # Overall pass/fail
        all_passed = all(result.gate_results.values())
        result.status = "pass" if all_passed else "needs_fix"
        
        logger.info(f"Accessibility check complete. Status: {result.status}")
        return result
    
    def _check_alt_text(self, prs: Presentation) -> Dict[str, Any]:
        """
        Check for missing alt-text on images.
        
        Args:
            prs: PowerPoint presentation object
            
        Returns:
            Dictionary with check results
        """
        logger.debug("Checking alt-text for images")
        
        missing_alt_text = []
        total_images = 0
        
        for slide_idx, slide in enumerate(prs.slides):
            for shape in slide.shapes:
                if self._is_image_shape(shape):
                    total_images += 1
                    
                    # Check if alt-text exists
                    if not self._has_alt_text(shape):
                        missing_alt_text.append({
                            "slide": slide_idx + 1,
                            "shape_name": shape.name if hasattr(shape, 'name') else "unnamed"
                        })
        
        result = {
            "passed": len(missing_alt_text) == 0,
            "missing_count": len(missing_alt_text),
            "total_images": total_images,
            "violations": [],
            "recommendations": []
        }
        
        if missing_alt_text:
            result["violations"].append(
                f"Found {len(missing_alt_text)} images without alt-text"
            )
            for item in missing_alt_text[:5]:  # Show first 5
                result["violations"].append(
                    f"  - Slide {item['slide']}: {item['shape_name']}"
                )
            if len(missing_alt_text) > 5:
                result["violations"].append(f"  ... and {len(missing_alt_text) - 5} more")
            
            result["recommendations"].append(
                "Add descriptive alt-text to all images for screen reader accessibility"
            )
        
        logger.debug(f"Alt-text check: {total_images} images, {len(missing_alt_text)} missing alt-text")
        return result
    
    def _check_contrast(self, prs: Presentation) -> Dict[str, Any]:
        """
        Check text/background contrast ratios.
        
        Args:
            prs: PowerPoint presentation object
            
        Returns:
            Dictionary with check results
        """
        logger.debug(f"Checking contrast ratios for WCAG {self.wcag_level.value}")
        
        violations = []
        total_text_elements = 0
        
        for slide_idx, slide in enumerate(prs.slides):
            # Get slide background color
            bg_color = self._get_slide_background_color(slide)
            
            for shape in slide.shapes:
                if hasattr(shape, 'text_frame') and shape.text_frame:
                    for para in shape.text_frame.paragraphs:
                        if not para.text.strip():
                            continue
                        
                        total_text_elements += 1
                        
                        for run in para.runs:
                            if not run.text.strip():
                                continue
                            
                            # Get text color
                            text_color = self._get_text_color(run)
                            if not text_color:
                                continue
                            
                            # Get font properties
                            font_size = self._get_font_size(run)
                            is_bold = run.font.bold if run.font.bold is not None else False
                            
                            # Calculate contrast ratio
                            contrast_ratio = ContrastRatio.calculate_contrast_ratio(
                                text_color, bg_color
                            )
                            
                            # Check WCAG compliance
                            if self.wcag_level == WCAGLevel.AA:
                                meets_standard = ContrastRatio.meets_wcag_aa(
                                    contrast_ratio, font_size, is_bold
                                )
                            else:
                                meets_standard = ContrastRatio.meets_wcag_aaa(
                                    contrast_ratio, font_size, is_bold
                                )
                            
                            if not meets_standard:
                                violations.append({
                                    "slide": slide_idx + 1,
                                    "text": run.text[:30] + "..." if len(run.text) > 30 else run.text,
                                    "contrast_ratio": round(contrast_ratio, 2),
                                    "font_size": font_size,
                                    "is_bold": is_bold,
                                    "text_color": text_color,
                                    "bg_color": bg_color
                                })
        
        result = {
            "passed": len(violations) == 0,
            "violation_count": len(violations),
            "total_elements": total_text_elements,
            "violations": [],
            "recommendations": []
        }
        
        if violations:
            result["violations"].append(
                f"Found {len(violations)} text elements with insufficient contrast"
            )
            
            # Show first few violations
            for v in violations[:3]:
                required_ratio = 3.0 if (v["font_size"] >= 18 or (v["font_size"] >= 14 and v["is_bold"])) else 4.5
                if self.wcag_level == WCAGLevel.AAA:
                    required_ratio = 4.5 if (v["font_size"] >= 18 or (v["font_size"] >= 14 and v["is_bold"])) else 7.0
                
                result["violations"].append(
                    f"  - Slide {v['slide']}: '{v['text']}' has ratio {v['contrast_ratio']}:1 "
                    f"(needs {required_ratio}:1)"
                )
            
            if len(violations) > 3:
                result["violations"].append(f"  ... and {len(violations) - 3} more")
            
            result["recommendations"].append(
                f"Adjust text or background colors to meet WCAG {self.wcag_level.value} contrast requirements"
            )
            result["recommendations"].append(
                "Consider using darker text on light backgrounds or lighter text on dark backgrounds"
            )
        
        logger.debug(f"Contrast check: {total_text_elements} text elements, {len(violations)} violations")
        return result
    
    def _check_reading_order(self, prs: Presentation) -> Dict[str, Any]:
        """
        Check if shapes have proper reading order.
        
        Args:
            prs: PowerPoint presentation object
            
        Returns:
            Dictionary with check results
        """
        logger.debug("Checking reading order of shapes")
        
        issues = []
        
        for slide_idx, slide in enumerate(prs.slides):
            shapes_with_text = []
            
            # Collect shapes with text and their positions
            for shape in slide.shapes:
                if hasattr(shape, 'text_frame') and shape.text_frame and shape.text_frame.text.strip():
                    shapes_with_text.append({
                        "shape": shape,
                        "top": shape.top if hasattr(shape, 'top') else 0,
                        "left": shape.left if hasattr(shape, 'left') else 0,
                        "text": shape.text_frame.text[:50]
                    })
            
            if len(shapes_with_text) > 1:
                # Sort by expected reading order (top to bottom, left to right)
                expected_order = sorted(shapes_with_text, key=lambda x: (x["top"], x["left"]))
                
                # Get actual shape order (z-order in slide)
                actual_order = shapes_with_text
                
                # Check if orders match
                for i, (expected, actual) in enumerate(zip(expected_order, actual_order)):
                    if expected["shape"] != actual["shape"]:
                        issues.append({
                            "slide": slide_idx + 1,
                            "expected_text": expected["text"],
                            "actual_text": actual["text"],
                            "position": i + 1
                        })
                        break  # Only report first mismatch per slide
        
        result = {
            "passed": len(issues) == 0,
            "issue_count": len(issues),
            "violations": [],
            "recommendations": []
        }
        
        if issues:
            result["violations"].append(
                f"Found {len(issues)} slides with potential reading order issues"
            )
            
            for issue in issues[:3]:
                result["violations"].append(
                    f"  - Slide {issue['slide']}: Shape at position {issue['position']} "
                    f"may be out of order"
                )
            
            if len(issues) > 3:
                result["violations"].append(f"  ... and {len(issues) - 3} more")
            
            result["recommendations"].append(
                "Adjust shape z-order to match logical reading order (top to bottom, left to right)"
            )
            result["recommendations"].append(
                "Use the Selection Pane in PowerPoint to reorder shapes appropriately"
            )
        
        logger.debug(f"Reading order check: {len(issues)} potential issues")
        return result
    
    def generate_alt_text(self, image_path: Optional[Path] = None, 
                         context: Optional[str] = None) -> str:
        """
        Generate alt-text for an image using AI.
        
        Args:
            image_path: Path to image file (if available)
            context: Context about the image usage
            
        Returns:
            Generated alt-text description
        """
        if self.openai_client and image_path and image_path.exists():
            try:
                import base64
                
                # Read and encode image
                with open(image_path, "rb") as image_file:
                    base64_image = base64.b64encode(image_file.read()).decode('utf-8')
                
                # Prepare prompt
                prompt = "Generate concise, descriptive alt-text for this image."
                if context:
                    prompt += f" Context: {context}"
                prompt += " The alt-text should be suitable for screen readers and describe the key visual elements."
                
                # Call OpenAI Vision API
                response = self.openai_client.chat.completions.create(
                    model="gpt-4-vision-preview",
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": prompt},
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:image/jpeg;base64,{base64_image}"
                                    }
                                }
                            ]
                        }
                    ],
                    max_tokens=150
                )
                
                alt_text = response.choices[0].message.content.strip()
                logger.debug(f"Generated alt-text: {alt_text[:100]}...")
                return alt_text
                
            except Exception as e:
                logger.error(f"Failed to generate alt-text with AI: {e}")
        
        # Fallback: Generate basic alt-text
        if context:
            return f"Image related to {context}"
        else:
            return "Decorative image"
    
    def add_alt_text_to_presentation(self, pptx_path: Path, output_path: Optional[Path] = None) -> Path:
        """
        Add alt-text to all images in a presentation.
        
        Args:
            pptx_path: Path to input PowerPoint file
            output_path: Path for output file (optional, defaults to input with _accessible suffix)
            
        Returns:
            Path to the updated presentation
        """
        logger.info(f"Adding alt-text to presentation: {pptx_path}")
        
        if output_path is None:
            output_path = pptx_path.parent / f"{pptx_path.stem}_accessible{pptx_path.suffix}"
        
        prs = Presentation(str(pptx_path))
        images_updated = 0
        
        for slide_idx, slide in enumerate(prs.slides):
            # Get slide context from title
            slide_context = None
            if hasattr(slide.shapes, 'title') and slide.shapes.title:
                slide_context = slide.shapes.title.text
            
            for shape in slide.shapes:
                if self._is_image_shape(shape) and not self._has_alt_text(shape):
                    # Generate alt-text
                    alt_text = self.generate_alt_text(context=slide_context)
                    
                    # Add alt-text to shape
                    self._set_alt_text(shape, alt_text)
                    images_updated += 1
                    
                    logger.debug(f"Added alt-text to image on slide {slide_idx + 1}")
        
        # Save updated presentation
        prs.save(str(output_path))
        
        logger.info(f"Updated {images_updated} images with alt-text. Saved to {output_path}")
        return output_path
    
    def fix_contrast_issues(self, pptx_path: Path, output_path: Optional[Path] = None) -> Path:
        """
        Automatically fix contrast issues in a presentation.
        
        Args:
            pptx_path: Path to input PowerPoint file
            output_path: Path for output file (optional)
            
        Returns:
            Path to the updated presentation
        """
        logger.info(f"Fixing contrast issues in presentation: {pptx_path}")
        
        if output_path is None:
            output_path = pptx_path.parent / f"{pptx_path.stem}_contrast_fixed{pptx_path.suffix}"
        
        prs = Presentation(str(pptx_path))
        fixes_applied = 0
        
        for slide_idx, slide in enumerate(prs.slides):
            bg_color = self._get_slide_background_color(slide)
            
            for shape in slide.shapes:
                if hasattr(shape, 'text_frame') and shape.text_frame:
                    for para in shape.text_frame.paragraphs:
                        if not para.text.strip():
                            continue
                        
                        for run in para.runs:
                            if not run.text.strip():
                                continue
                            
                            text_color = self._get_text_color(run)
                            if not text_color:
                                continue
                            
                            font_size = self._get_font_size(run)
                            is_bold = run.font.bold if run.font.bold is not None else False
                            
                            contrast_ratio = ContrastRatio.calculate_contrast_ratio(
                                text_color, bg_color
                            )
                            
                            # Check if adjustment needed
                            needs_fix = False
                            if self.wcag_level == WCAGLevel.AA:
                                needs_fix = not ContrastRatio.meets_wcag_aa(
                                    contrast_ratio, font_size, is_bold
                                )
                            else:
                                needs_fix = not ContrastRatio.meets_wcag_aaa(
                                    contrast_ratio, font_size, is_bold
                                )
                            
                            if needs_fix:
                                # Adjust text color for better contrast
                                new_color = self._adjust_color_for_contrast(
                                    text_color, bg_color, font_size, is_bold
                                )
                                
                                # Apply new color
                                run.font.color.rgb = RGBColor(*new_color)
                                fixes_applied += 1
        
        # Save updated presentation
        prs.save(str(output_path))
        
        logger.info(f"Fixed {fixes_applied} contrast issues. Saved to {output_path}")
        return output_path
    
    def _is_image_shape(self, shape) -> bool:
        """Check if a shape is an image."""
        return (hasattr(shape, 'shape_type') and 
                shape.shape_type == MSO_SHAPE_TYPE.PICTURE)
    
    def _has_alt_text(self, shape) -> bool:
        """Check if a shape has alt-text."""
        try:
            # Check for alt_text property
            if hasattr(shape, '_element'):
                # Access the underlying XML element
                cNvPr = shape._element.find('.//p:cNvPr', 
                                           {'p': 'http://schemas.openxmlformats.org/presentationml/2006/main'})
                if cNvPr is not None:
                    title = cNvPr.get('title', '')
                    descr = cNvPr.get('descr', '')
                    return bool(title or descr)
        except Exception as e:
            logger.debug(f"Error checking alt-text: {e}")
        
        return False
    
    def _set_alt_text(self, shape, alt_text: str) -> None:
        """Set alt-text for a shape."""
        try:
            if hasattr(shape, '_element'):
                # Access the underlying XML element
                cNvPr = shape._element.find('.//p:cNvPr', 
                                           {'p': 'http://schemas.openxmlformats.org/presentationml/2006/main'})
                if cNvPr is not None:
                    cNvPr.set('descr', alt_text)
                    logger.debug(f"Set alt-text: {alt_text[:50]}...")
        except Exception as e:
            logger.error(f"Failed to set alt-text: {e}")
    
    def _get_slide_background_color(self, slide) -> Tuple[int, int, int]:
        """
        Get the background color of a slide.
        
        Returns RGB tuple, defaults to white if not found.
        """
        # Default to white background
        default_color = (255, 255, 255)
        
        try:
            # Try to get background from slide properties
            if hasattr(slide, 'background') and slide.background:
                if hasattr(slide.background, 'fill'):
                    fill = slide.background.fill
                    if hasattr(fill, 'fore_color') and fill.fore_color.rgb:
                        rgb = fill.fore_color.rgb
                        return (rgb[0], rgb[1], rgb[2])
        except Exception as e:
            logger.debug(f"Could not get slide background: {e}")
        
        return default_color
    
    def _get_text_color(self, run) -> Optional[Tuple[int, int, int]]:
        """Get RGB color of text run."""
        try:
            if run.font.color and hasattr(run.font.color, 'rgb') and run.font.color.rgb:
                rgb = run.font.color.rgb
                # Convert RGBColor to tuple
                if hasattr(rgb, '__iter__'):
                    return tuple(rgb)
                else:
                    # Extract RGB values from integer
                    r = (rgb >> 16) & 0xFF
                    g = (rgb >> 8) & 0xFF
                    b = rgb & 0xFF
                    return (r, g, b)
        except Exception as e:
            logger.debug(f"Could not get text color: {e}")
        
        # Default to black if color not found
        return (0, 0, 0)
    
    def _get_font_size(self, run) -> float:
        """Get font size in points."""
        try:
            if run.font.size:
                return run.font.size.pt
        except Exception:
            pass
        
        # Default to 12pt if not specified
        return 12.0
    
    def _adjust_color_for_contrast(self, text_color: Tuple[int, int, int],
                                  bg_color: Tuple[int, int, int],
                                  font_size: float,
                                  is_bold: bool) -> Tuple[int, int, int]:
        """
        Adjust text color to meet contrast requirements.
        
        Args:
            text_color: Current text RGB color
            bg_color: Background RGB color
            font_size: Font size in points
            is_bold: Whether text is bold
            
        Returns:
            Adjusted RGB color tuple
        """
        # Determine if we need to make text lighter or darker
        bg_luminance = ContrastRatio.calculate_luminance(bg_color)
        
        if bg_luminance > 0.5:
            # Light background - make text darker
            target_color = (0, 0, 0)  # Black
        else:
            # Dark background - make text lighter
            target_color = (255, 255, 255)  # White
        
        # Gradually adjust color until contrast requirement is met
        steps = 10
        for i in range(1, steps + 1):
            ratio = i / steps
            
            # Interpolate between current and target color
            new_color = (
                int(text_color[0] + (target_color[0] - text_color[0]) * ratio),
                int(text_color[1] + (target_color[1] - text_color[1]) * ratio),
                int(text_color[2] + (target_color[2] - text_color[2]) * ratio)
            )
            
            # Check if this meets requirements
            contrast_ratio = ContrastRatio.calculate_contrast_ratio(new_color, bg_color)
            
            if self.wcag_level == WCAGLevel.AA:
                if ContrastRatio.meets_wcag_aa(contrast_ratio, font_size, is_bold):
                    return new_color
            else:
                if ContrastRatio.meets_wcag_aaa(contrast_ratio, font_size, is_bold):
                    return new_color
        
        # If still not meeting requirements, use the target color
        return target_color