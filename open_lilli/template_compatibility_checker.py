"""Template compatibility checker for validating templates."""

import logging
from typing import List

from .models import TemplateValidationResult, TemplateIssue, QualityGates
from .template_parser import TemplateParser

logger = logging.getLogger(__name__)


class TemplateCompatibilityChecker:
    """
    Scans a template for potential issues like missing placeholder types,
    invalid color schemes, and insufficient contrast.
    """

    def __init__(self, template_parser: TemplateParser, quality_gates: QualityGates):
        """
        Initialize the checker.

        Args:
            template_parser: An instance of TemplateParser for the template to be checked.
            quality_gates: Quality gates configuration.
        """
        self.parser = template_parser
        self.quality_gates = quality_gates
        self.issues: List[TemplateIssue] = []

    def run_checks(self) -> TemplateValidationResult:
        """
        Run all compatibility checks and return a report.

        Returns:
            A TemplateValidationResult object with the list of found issues.
        """
        self.issues = []
        self._check_missing_layouts()
        self._check_color_contrast()
        self._check_font_availability()
        
        status = "pass" if not self.issues else "fail"
        
        result = TemplateValidationResult(
            status=status,
            issues=self.issues,
            summary=f"Validation {status.upper()}: Found {len(self.issues)} issues."
        )
        logger.info(f"Template validation finished for {self.parser.template_path}. Status: {status}, Issues: {len(self.issues)}")
        return result

    def _add_issue(self, check_id: str, severity: str, message: str, suggestion: str):
        """Helper method to add a new issue to the list."""
        issue = TemplateIssue(
            check_id=check_id,
            severity=severity,
            message=message,
            suggestion=suggestion
        )
        self.issues.append(issue)
        logger.debug(f"Added issue: {issue.check_id} - {issue.message}")

    def _check_missing_layouts(self):
        """Check for missing essential slide layouts."""
        essential_layouts = ["title", "content", "section", "two_column"]
        available_layouts = self.parser.list_available_layouts()
        
        for layout in essential_layouts:
            if layout not in available_layouts:
                self._add_issue(
                    check_id="missing_layout",
                    severity="high",
                    message=f"Essential layout type '{layout}' is missing.",
                    suggestion=f"Ensure your template has a slide layout that can be classified as '{layout}'. This typically requires a combination of placeholders like a title and content area."
                )

    def _check_color_contrast(self):
        """Check for color contrast issues between text and background."""
        # This is a simplified check. A full implementation would need to render text
        # on backgrounds and calculate APCA or WCAG contrast ratios.
        # For now, we'll check some common placeholder styles.
        
        placeholder_styles = self.parser.template_style.placeholder_styles
        for ph_type, style in placeholder_styles.items():
            if style.default_font and style.default_font.color and style.fill_color:
                # A more robust check would use a proper color library
                # For this example, we'll do a very naive check.
                try:
                    text_color_val = int(style.default_font.color.lstrip('#'), 16)
                    bg_color_val = int(style.fill_color.lstrip('#'), 16)
                    
                    # This is not a real contrast calculation, just a placeholder for the logic
                    if abs(text_color_val - bg_color_val) < 0x333333: # Arbitrary threshold
                         self._add_issue(
                            check_id="low_contrast",
                            severity="medium",
                            message=f"Potential low contrast in placeholder '{style.type_name}' (Text: {style.default_font.color}, Background: {style.fill_color}).",
                            suggestion="Ensure text color has sufficient contrast against the placeholder's background color. Use a contrast checker tool for accurate measurement (e.g., APCA)."
                        )
                except (ValueError, TypeError):
                    # Ignore if colors are not valid hex strings
                    continue

    def _check_font_availability(self):
        """Check if fonts specified in the template are common/system fonts."""
        # This is a heuristic-based check. It doesn't guarantee font availability on all systems.
        common_fonts = [
            "Arial", "Calibri", "Courier New", "Georgia", "Helvetica", "Lucida Sans",
            "Tahoma", "Times New Roman", "Trebuchet MS", "Verdana"
        ]
        
        fonts_to_check = set()
        if self.parser.template_style.master_font:
            fonts_to_check.add(self.parser.template_style.master_font.name)
        
        for style in self.parser.template_style.placeholder_styles.values():
            if style.default_font:
                fonts_to_check.add(style.default_font.name)

        for font_name in fonts_to_check:
            if font_name and font_name not in common_fonts:
                 self._add_issue(
                    check_id="uncommon_font",
                    severity="low",
                    message=f"Template uses an uncommon font: '{font_name}'.",
                    suggestion=f"The font '{font_name}' may not be available on all systems, which could lead to incorrect rendering. Consider using a more common web-safe or system font."
                )