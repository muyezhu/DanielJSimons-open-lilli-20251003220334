"""Template compatibility checker for validating PowerPoint templates."""

import logging
from typing import Dict, List, Optional, Tuple
from pathlib import Path

from pptx import Presentation
from pptx.slide import SlideLayout
from pptx.enum.shapes import MSO_SHAPE_TYPE

from .models import TemplateStyle
from .template_parser import TemplateParser

logger = logging.getLogger(__name__)


class TemplateCompatibilityIssue:
    """Represents a single compatibility issue found in a template."""
    
    def __init__(
        self,
        severity: str,  # "error", "warning", "info"
        category: str,  # "placeholder", "color", "contrast", "layout"
        message: str,
        suggestion: Optional[str] = None,
        layout_index: Optional[int] = None
    ):
        """
        Initialize a compatibility issue.
        
        Args:
            severity: Severity level of the issue
            category: Category of the issue
            message: Detailed message about the issue
            suggestion: Optional suggestion for fixing the issue
            layout_index: Optional layout index where issue was found
        """
        self.severity = severity
        self.category = category
        self.message = message
        self.suggestion = suggestion
        self.layout_index = layout_index
    
    def __repr__(self) -> str:
        """String representation of the issue."""
        layout_info = f" (Layout {self.layout_index})" if self.layout_index is not None else ""
        return f"[{self.severity.upper()}] {self.category}{layout_info}: {self.message}"


class TemplateCompatibilityReport:
    """Report containing all compatibility issues found in a template."""
    
    def __init__(self, template_path: str):
        """
        Initialize a compatibility report.
        
        Args:
            template_path: Path to the template file
        """
        self.template_path = template_path
        self.issues: List[TemplateCompatibilityIssue] = []
        self.passed_checks: List[str] = []
        self.metadata: Dict[str, any] = {}
    
    def add_issue(self, issue: TemplateCompatibilityIssue) -> None:
        """Add an issue to the report."""
        self.issues.append(issue)
        logger.debug(f"Added issue: {issue}")
    
    def add_passed_check(self, check_name: str) -> None:
        """Record a passed check."""
        self.passed_checks.append(check_name)
        logger.debug(f"Passed check: {check_name}")
    
    def has_errors(self) -> bool:
        """Check if report contains any errors."""
        return any(issue.severity == "error" for issue in self.issues)
    
    def has_warnings(self) -> bool:
        """Check if report contains any warnings."""
        return any(issue.severity == "warning" for issue in self.issues)
    
    def get_issues_by_severity(self, severity: str) -> List[TemplateCompatibilityIssue]:
        """Get all issues of a specific severity."""
        return [issue for issue in self.issues if issue.severity == severity]
    
    def get_issues_by_category(self, category: str) -> List[TemplateCompatibilityIssue]:
        """Get all issues of a specific category."""
        return [issue for issue in self.issues if issue.category == category]
    
    def to_dict(self) -> Dict[str, any]:
        """Convert report to dictionary format."""
        return {
            "template_path": self.template_path,
            "total_issues": len(self.issues),
            "errors": len(self.get_issues_by_severity("error")),
            "warnings": len(self.get_issues_by_severity("warning")),
            "info": len(self.get_issues_by_severity("info")),
            "passed_checks": len(self.passed_checks),
            "issues": [
                {
                    "severity": issue.severity,
                    "category": issue.category,
                    "message": issue.message,
                    "suggestion": issue.suggestion,
                    "layout_index": issue.layout_index
                }
                for issue in self.issues
            ],
            "passed": self.passed_checks,
            "metadata": self.metadata
        }
    
    def print_summary(self) -> None:
        """Print a human-readable summary of the report."""
        print(f"\n=== Template Compatibility Report ===")
        print(f"Template: {self.template_path}")
        print(f"Total Issues: {len(self.issues)}")
        print(f"  - Errors: {len(self.get_issues_by_severity('error'))}")
        print(f"  - Warnings: {len(self.get_issues_by_severity('warning'))}")
        print(f"  - Info: {len(self.get_issues_by_severity('info'))}")
        print(f"Passed Checks: {len(self.passed_checks)}")
        
        if self.issues:
            print("\n--- Issues Found ---")
            for issue in self.issues:
                print(f"\n{issue}")
                if issue.suggestion:
                    print(f"  → Suggestion: {issue.suggestion}")
        
        if self.passed_checks:
            print("\n--- Passed Checks ---")
            for check in self.passed_checks:
                print(f"  ✓ {check}")


class TemplateCompatibilityChecker:
    """Checks PowerPoint templates for compatibility issues."""
    
    # Essential placeholder types that should be present
    ESSENTIAL_PLACEHOLDER_TYPES = {
        1: "TITLE",       # Title placeholder
        2: "BODY",        # Body/content placeholder
    }
    
    # Recommended placeholder types for full functionality
    RECOMMENDED_PLACEHOLDER_TYPES = {
        18: "PICTURE",    # Picture placeholder
        14: "CHART",      # Chart placeholder
        15: "TABLE",      # Table placeholder
    }
    
    # Minimum contrast ratios (WCAG AA standards)
    MIN_CONTRAST_NORMAL_TEXT = 4.5
    MIN_CONTRAST_LARGE_TEXT = 3.0
    
    # Minimum APCA Lc values
    MIN_APCA_LC_BODY = 45.0
    MIN_APCA_LC_TITLE = 60.0
    
    def __init__(self):
        """Initialize the compatibility checker."""
        logger.info("TemplateCompatibilityChecker initialized")
    
    def check_template(
        self,
        template_path: str,
        strict_mode: bool = False
    ) -> TemplateCompatibilityReport:
        """
        Run comprehensive compatibility checks on a template.
        
        Args:
            template_path: Path to the PowerPoint template file
            strict_mode: If True, warnings become errors
            
        Returns:
            TemplateCompatibilityReport with all issues found
        """
        logger.info(f"Checking template compatibility: {template_path}")
        report = TemplateCompatibilityReport(template_path)
        
        try:
            # Parse the template
            template_parser = TemplateParser(template_path)
            
            # Store metadata
            report.metadata = {
                "total_layouts": len(template_parser.prs.slide_layouts),
                "available_layout_types": template_parser.list_available_layouts(),
                "theme_colors": list(template_parser.palette.keys()),
                "strict_mode": strict_mode
            }
            
            # Run all checks
            self._check_placeholder_coverage(template_parser, report, strict_mode)
            self._check_color_scheme(template_parser, report, strict_mode)
            self._check_contrast_ratios(template_parser, report, strict_mode)
            self._check_layout_variety(template_parser, report, strict_mode)
            self._check_font_availability(template_parser, report, strict_mode)
            self._check_bullet_styles(template_parser, report, strict_mode)
            self._check_slide_dimensions(template_parser, report, strict_mode)
            
            # Summary
            if not report.has_errors():
                if not report.has_warnings():
                    logger.info("Template passed all compatibility checks")
                else:
                    logger.info(f"Template passed with {len(report.get_issues_by_severity('warning'))} warnings")
            else:
                logger.warning(f"Template has {len(report.get_issues_by_severity('error'))} compatibility errors")
            
        except Exception as e:
            logger.error(f"Failed to check template: {e}")
            report.add_issue(TemplateCompatibilityIssue(
                severity="error",
                category="general",
                message=f"Failed to parse template: {str(e)}",
                suggestion="Ensure the file is a valid PowerPoint template (.pptx)"
            ))
        
        return report
    
    def _check_placeholder_coverage(
        self,
        parser: TemplateParser,
        report: TemplateCompatibilityReport,
        strict_mode: bool
    ) -> None:
        """Check if template has required placeholder types."""
        logger.debug("Checking placeholder coverage")
        
        # Collect all placeholder types across all layouts
        found_placeholder_types = set()
        placeholder_count_by_type = {}
        
        for i, layout in enumerate(parser.prs.slide_layouts):
            for placeholder in layout.placeholders:
                ph_type = placeholder.placeholder_format.type
                found_placeholder_types.add(ph_type)
                placeholder_count_by_type[ph_type] = placeholder_count_by_type.get(ph_type, 0) + 1
        
        # Check for essential placeholders
        for ph_type, name in self.ESSENTIAL_PLACEHOLDER_TYPES.items():
            if ph_type not in found_placeholder_types:
                report.add_issue(TemplateCompatibilityIssue(
                    severity="error",
                    category="placeholder",
                    message=f"Missing essential placeholder type: {name} (type {ph_type})",
                    suggestion=f"Add at least one {name} placeholder to your template layouts"
                ))
            else:
                report.add_passed_check(f"Essential placeholder type {name} found ({placeholder_count_by_type[ph_type]} instances)")
        
        # Check for recommended placeholders
        for ph_type, name in self.RECOMMENDED_PLACEHOLDER_TYPES.items():
            if ph_type not in found_placeholder_types:
                severity = "error" if strict_mode else "warning"
                report.add_issue(TemplateCompatibilityIssue(
                    severity=severity,
                    category="placeholder",
                    message=f"Missing recommended placeholder type: {name} (type {ph_type})",
                    suggestion=f"Consider adding {name} placeholders for richer content support"
                ))
            else:
                report.add_passed_check(f"Recommended placeholder type {name} found ({placeholder_count_by_type[ph_type]} instances)")
        
        # Check individual layouts for minimum placeholders
        for i, layout in enumerate(parser.prs.slide_layouts):
            layout_type = parser.get_layout_type_by_id(i)
            placeholder_count = len(layout.placeholders)
            
            if placeholder_count == 0 and layout_type != "blank":
                severity = "error" if strict_mode else "warning"
                report.add_issue(TemplateCompatibilityIssue(
                    severity=severity,
                    category="layout",
                    message=f"Layout '{layout_type}' (index {i}) has no placeholders",
                    suggestion="Add placeholders or mark as blank layout",
                    layout_index=i
                ))
    
    def _check_color_scheme(
        self,
        parser: TemplateParser,
        report: TemplateCompatibilityReport,
        strict_mode: bool
    ) -> None:
        """Check if color scheme is valid and complete."""
        logger.debug("Checking color scheme")
        
        required_colors = ["dk1", "lt1", "acc1", "acc2"]
        optional_colors = ["acc3", "acc4", "acc5", "acc6"]
        
        palette = parser.palette
        
        # Check required colors
        for color_name in required_colors:
            if color_name not in palette:
                report.add_issue(TemplateCompatibilityIssue(
                    severity="error",
                    category="color",
                    message=f"Missing required theme color: {color_name}",
                    suggestion="Define all required theme colors in your template"
                ))
            else:
                # Validate color format
                color_value = palette[color_name]
                if not self._is_valid_hex_color(color_value):
                    report.add_issue(TemplateCompatibilityIssue(
                        severity="warning",
                        category="color",
                        message=f"Invalid color format for {color_name}: {color_value}",
                        suggestion="Use standard hex format (#RRGGBB)"
                    ))
                else:
                    report.add_passed_check(f"Required theme color {color_name} is valid")
        
        # Check optional colors
        missing_optional = []
        for color_name in optional_colors:
            if color_name not in palette:
                missing_optional.append(color_name)
        
        if missing_optional:
            severity = "info"
            report.add_issue(TemplateCompatibilityIssue(
                severity=severity,
                category="color",
                message=f"Missing optional theme colors: {', '.join(missing_optional)}",
                suggestion="Consider defining all accent colors for more variety"
            ))
    
    def _check_contrast_ratios(
        self,
        parser: TemplateParser,
        report: TemplateCompatibilityReport,
        strict_mode: bool
    ) -> None:
        """Check color contrast ratios for accessibility."""
        logger.debug("Checking contrast ratios")
        
        palette = parser.palette
        
        # Common text/background combinations to check
        combinations_to_check = [
            ("dk1", "lt1", "Dark text on light background"),
            ("lt1", "dk1", "Light text on dark background"),
            ("acc1", "lt1", "Accent 1 on light background"),
            ("acc2", "lt1", "Accent 2 on light background"),
        ]
        
        for fg_color_name, bg_color_name, description in combinations_to_check:
            if fg_color_name in palette and bg_color_name in palette:
                fg_color = palette[fg_color_name]
                bg_color = palette[bg_color_name]
                
                # Calculate contrast ratio
                contrast_ratio = self._calculate_contrast_ratio(fg_color, bg_color)
                
                # Calculate APCA Lc
                apca_lc = self._calculate_apca_lc(fg_color, bg_color)
                abs_apca_lc = abs(apca_lc)
                
                # Check against minimums
                if contrast_ratio < self.MIN_CONTRAST_NORMAL_TEXT:
                    severity = "warning"  # Not error since APCA is preferred
                    report.add_issue(TemplateCompatibilityIssue(
                        severity=severity,
                        category="contrast",
                        message=f"{description}: Contrast ratio {contrast_ratio:.2f} is below WCAG AA minimum ({self.MIN_CONTRAST_NORMAL_TEXT})",
                        suggestion=f"Adjust colors to improve contrast between {fg_color_name} and {bg_color_name}"
                    ))
                
                # Check APCA Lc
                if abs_apca_lc < self.MIN_APCA_LC_BODY:
                    severity = "error" if strict_mode else "warning"
                    report.add_issue(TemplateCompatibilityIssue(
                        severity=severity,
                        category="contrast",
                        message=f"{description}: APCA Lc {apca_lc:.1f} (absolute: {abs_apca_lc:.1f}) is below recommended minimum ({self.MIN_APCA_LC_BODY})",
                        suggestion=f"Increase contrast between {fg_color_name} and {bg_color_name} for better readability"
                    ))
                else:
                    report.add_passed_check(f"{description}: Good contrast (APCA Lc: {apca_lc:.1f})")
    
    def _check_layout_variety(
        self,
        parser: TemplateParser,
        report: TemplateCompatibilityReport,
        strict_mode: bool
    ) -> None:
        """Check if template has sufficient layout variety."""
        logger.debug("Checking layout variety")
        
        available_layouts = parser.list_available_layouts()
        
        # Minimum recommended layouts
        recommended_layouts = ["title", "content", "section", "blank"]
        missing_layouts = []
        
        for layout_type in recommended_layouts:
            if layout_type not in available_layouts:
                missing_layouts.append(layout_type)
        
        if missing_layouts:
            severity = "warning" if not strict_mode else "error"
            report.add_issue(TemplateCompatibilityIssue(
                severity=severity,
                category="layout",
                message=f"Missing recommended layout types: {', '.join(missing_layouts)}",
                suggestion="Add more layout variety for better presentation flexibility"
            ))
        else:
            report.add_passed_check(f"All recommended layout types present")
        
        # Check for good variety
        if len(available_layouts) < 4:
            report.add_issue(TemplateCompatibilityIssue(
                severity="warning",
                category="layout",
                message=f"Limited layout variety: only {len(available_layouts)} layout types available",
                suggestion="Consider adding more layout types (image, two_column, chart, etc.)"
            ))
        else:
            report.add_passed_check(f"Good layout variety: {len(available_layouts)} layout types")
    
    def _check_font_availability(
        self,
        parser: TemplateParser,
        report: TemplateCompatibilityReport,
        strict_mode: bool
    ) -> None:
        """Check if fonts are properly defined."""
        logger.debug("Checking font availability")
        
        template_style = parser.template_style
        
        # Check theme fonts
        if not template_style.theme_fonts:
            report.add_issue(TemplateCompatibilityIssue(
                severity="warning",
                category="font",
                message="No theme fonts defined",
                suggestion="Define major and minor fonts in the template theme"
            ))
        else:
            if "major" not in template_style.theme_fonts:
                report.add_issue(TemplateCompatibilityIssue(
                    severity="warning",
                    category="font",
                    message="No major (heading) font defined",
                    suggestion="Define a major font for headings"
                ))
            else:
                report.add_passed_check(f"Major font defined: {template_style.theme_fonts['major']}")
            
            if "minor" not in template_style.theme_fonts:
                report.add_issue(TemplateCompatibilityIssue(
                    severity="warning",
                    category="font",
                    message="No minor (body) font defined",
                    suggestion="Define a minor font for body text"
                ))
            else:
                report.add_passed_check(f"Minor font defined: {template_style.theme_fonts['minor']}")
        
        # Check master font
        if not template_style.master_font:
            report.add_issue(TemplateCompatibilityIssue(
                severity="info",
                category="font",
                message="No master font information extracted",
                suggestion="Ensure slide master has default font settings"
            ))
        else:
            report.add_passed_check(f"Master font defined: {template_style.master_font.name}")
    
    def _check_bullet_styles(
        self,
        parser: TemplateParser,
        report: TemplateCompatibilityReport,
        strict_mode: bool
    ) -> None:
        """Check if bullet styles are properly defined."""
        logger.debug("Checking bullet styles")
        
        template_style = parser.template_style
        
        # Check if any bullet styles are defined
        has_bullet_styles = False
        for ph_style in template_style.placeholder_styles.values():
            if ph_style.bullet_styles:
                has_bullet_styles = True
                break
        
        if not has_bullet_styles:
            report.add_issue(TemplateCompatibilityIssue(
                severity="info",
                category="bullet",
                message="No bullet styles defined in template",
                suggestion="Define bullet styles for content placeholders"
            ))
        else:
            # Check for multi-level bullet support
            max_bullet_levels = 0
            for ph_style in template_style.placeholder_styles.values():
                if ph_style.bullet_styles:
                    levels = {bullet.indent_level for bullet in ph_style.bullet_styles}
                    max_bullet_levels = max(max_bullet_levels, len(levels))
            
            if max_bullet_levels < 2:
                report.add_issue(TemplateCompatibilityIssue(
                    severity="info",
                    category="bullet",
                    message="Limited bullet hierarchy support (only 1 level)",
                    suggestion="Consider defining multiple bullet levels for better content structure"
                ))
            else:
                report.add_passed_check(f"Bullet hierarchy supported: {max_bullet_levels} levels")
    
    def _check_slide_dimensions(
        self,
        parser: TemplateParser,
        report: TemplateCompatibilityReport,
        strict_mode: bool
    ) -> None:
        """Check if slide dimensions are standard."""
        logger.debug("Checking slide dimensions")
        
        width, height = parser.get_slide_size()
        
        # Convert EMU to inches
        width_inches = width / 914400
        height_inches = height / 914400
        
        # Standard dimensions (16:9 and 4:3)
        standard_dimensions = [
            (10, 5.625, "16:9 Standard"),
            (13.333, 7.5, "16:9 Widescreen"),
            (10, 7.5, "4:3 Standard"),
        ]
        
        # Check if dimensions match any standard
        is_standard = False
        tolerance = 0.1  # inches
        
        for std_width, std_height, name in standard_dimensions:
            if (abs(width_inches - std_width) < tolerance and 
                abs(height_inches - std_height) < tolerance):
                is_standard = True
                report.add_passed_check(f"Standard slide dimensions: {name}")
                break
        
        if not is_standard:
            report.add_issue(TemplateCompatibilityIssue(
                severity="info",
                category="layout",
                message=f"Non-standard slide dimensions: {width_inches:.2f}\" x {height_inches:.2f}\"",
                suggestion="Consider using standard dimensions for better compatibility"
            ))
    
    def _is_valid_hex_color(self, color: str) -> bool:
        """Check if a color string is valid hex format."""
        if not color or not color.startswith("#"):
            return False
        
        hex_part = color[1:]
        if len(hex_part) not in [3, 6]:
            return False
        
        try:
            int(hex_part, 16)
            return True
        except ValueError:
            return False
    
    def _hex_to_rgb(self, hex_color: str) -> Tuple[int, int, int]:
        """Convert hex color to RGB tuple."""
        hex_color = hex_color.lstrip("#")
        if len(hex_color) == 3:
            hex_color = "".join([c*2 for c in hex_color])
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
    
    def _calculate_contrast_ratio(self, fg_hex: str, bg_hex: str) -> float:
        """Calculate WCAG contrast ratio between two colors."""
        def relative_luminance(rgb: Tuple[int, int, int]) -> float:
            """Calculate relative luminance of a color."""
            r, g, b = [x/255.0 for x in rgb]
            
            # Apply gamma correction
            r = r/12.92 if r <= 0.03928 else ((r + 0.055)/1.055) ** 2.4
            g = g/12.92 if g <= 0.03928 else ((g + 0.055)/1.055) ** 2.4
            b = b/12.92 if b <= 0.03928 else ((b + 0.055)/1.055) ** 2.4
            
            return 0.2126 * r + 0.7152 * g + 0.0722 * b
        
        fg_rgb = self._hex_to_rgb(fg_hex)
        bg_rgb = self._hex_to_rgb(bg_hex)
        
        l1 = relative_luminance(fg_rgb)
        l2 = relative_luminance(bg_rgb)
        
        # Ensure l1 is the lighter color
        if l1 < l2:
            l1, l2 = l2, l1
        
        return (l1 + 0.05) / (l2 + 0.05)
    
    def _calculate_apca_lc(self, text_hex: str, bg_hex: str) -> float:
        """
        Calculate APCA Lightness Contrast (Lc) value.
        
        Args:
            text_hex: Text color in hex format
            bg_hex: Background color in hex format
            
        Returns:
            APCA Lc value (positive for dark text on light, negative for light text on dark)
        """
        def srgb_to_y(rgb: Tuple[int, int, int]) -> float:
            """Convert sRGB to APCA Y (luminance)."""
            r, g, b = [x/255.0 for x in rgb]
            
            # APCA uses different coefficients
            r = r ** 2.4 if r > 0.022 else r / 12.92
            g = g ** 2.4 if g > 0.022 else g / 12.92
            b = b ** 2.4 if b > 0.022 else b / 12.92
            
            return 0.2126729 * r + 0.7151522 * g + 0.0721750 * b
        
        text_rgb = self._hex_to_rgb(text_hex)
        bg_rgb = self._hex_to_rgb(bg_hex)
        
        text_y = srgb_to_y(text_rgb)
        bg_y = srgb_to_y(bg_rgb)
        
        # APCA soft clamp
        text_y = max(0.0, min(1.0, text_y))
        bg_y = max(0.0, min(1.0, bg_y))
        
        # Calculate Lc
        if bg_y > text_y:
            # Dark text on light background (positive Lc)
            sapc = (bg_y ** 1.14 - text_y ** 1.14) * 1.14
            return sapc * 100
        else:
            # Light text on dark background (negative Lc)
            sapc = (bg_y ** 1.14 - text_y ** 1.14) * 1.14
            return sapc * 100
    
    def abort_or_warn(
        self,
        report: TemplateCompatibilityReport,
        abort_on_errors: bool = True
    ) -> bool:
        """
        Decide whether to abort or just warn based on the report.
        
        Args:
            report: Compatibility report
            abort_on_errors: If True, return False (abort) on errors
            
        Returns:
            True if safe to proceed, False if should abort
        """
        if report.has_errors() and abort_on_errors:
            logger.error(f"Template has {len(report.get_issues_by_severity('error'))} errors - aborting")
            return False
        
        if report.has_warnings():
            logger.warning(f"Template has {len(report.get_issues_by_severity('warning'))} warnings - proceeding with caution")
        
        return True