"""Tests for template compatibility checker (T-101)."""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from open_lilli.template_compatibility_checker import (
    TemplateCompatibilityChecker,
    TemplateCompatibilityIssue,
    TemplateCompatibilityReport
)


class TestTemplateCompatibilityIssue:
    """Test the TemplateCompatibilityIssue class."""
    
    def test_issue_creation(self):
        """Test creating a compatibility issue."""
        issue = TemplateCompatibilityIssue(
            severity="error",
            category="placeholder",
            message="Missing TITLE placeholder",
            suggestion="Add a title placeholder",
            layout_index=0
        )
        
        assert issue.severity == "error"
        assert issue.category == "placeholder"
        assert issue.message == "Missing TITLE placeholder"
        assert issue.suggestion == "Add a title placeholder"
        assert issue.layout_index == 0
    
    def test_issue_repr(self):
        """Test string representation of issue."""
        issue = TemplateCompatibilityIssue(
            severity="warning",
            category="color",
            message="Invalid color",
            layout_index=2
        )
        
        repr_str = repr(issue)
        assert "[WARNING]" in repr_str
        assert "color" in repr_str
        assert "(Layout 2)" in repr_str
        assert "Invalid color" in repr_str


class TestTemplateCompatibilityReport:
    """Test the TemplateCompatibilityReport class."""
    
    def test_report_creation(self):
        """Test creating a compatibility report."""
        report = TemplateCompatibilityReport("template.pptx")
        
        assert report.template_path == "template.pptx"
        assert len(report.issues) == 0
        assert len(report.passed_checks) == 0
        assert not report.has_errors()
        assert not report.has_warnings()
    
    def test_add_issue(self):
        """Test adding issues to report."""
        report = TemplateCompatibilityReport("template.pptx")
        
        issue1 = TemplateCompatibilityIssue("error", "placeholder", "Missing placeholder")
        issue2 = TemplateCompatibilityIssue("warning", "color", "Poor contrast")
        
        report.add_issue(issue1)
        report.add_issue(issue2)
        
        assert len(report.issues) == 2
        assert report.has_errors()
        assert report.has_warnings()
    
    def test_add_passed_check(self):
        """Test recording passed checks."""
        report = TemplateCompatibilityReport("template.pptx")
        
        report.add_passed_check("Essential placeholders present")
        report.add_passed_check("Color scheme valid")
        
        assert len(report.passed_checks) == 2
        assert "Essential placeholders present" in report.passed_checks
    
    def test_get_issues_by_severity(self):
        """Test filtering issues by severity."""
        report = TemplateCompatibilityReport("template.pptx")
        
        report.add_issue(TemplateCompatibilityIssue("error", "placeholder", "Error 1"))
        report.add_issue(TemplateCompatibilityIssue("warning", "color", "Warning 1"))
        report.add_issue(TemplateCompatibilityIssue("error", "contrast", "Error 2"))
        report.add_issue(TemplateCompatibilityIssue("info", "font", "Info 1"))
        
        errors = report.get_issues_by_severity("error")
        warnings = report.get_issues_by_severity("warning")
        info = report.get_issues_by_severity("info")
        
        assert len(errors) == 2
        assert len(warnings) == 1
        assert len(info) == 1
    
    def test_get_issues_by_category(self):
        """Test filtering issues by category."""
        report = TemplateCompatibilityReport("template.pptx")
        
        report.add_issue(TemplateCompatibilityIssue("error", "placeholder", "Issue 1"))
        report.add_issue(TemplateCompatibilityIssue("warning", "color", "Issue 2"))
        report.add_issue(TemplateCompatibilityIssue("error", "placeholder", "Issue 3"))
        
        placeholder_issues = report.get_issues_by_category("placeholder")
        color_issues = report.get_issues_by_category("color")
        
        assert len(placeholder_issues) == 2
        assert len(color_issues) == 1
    
    def test_to_dict(self):
        """Test converting report to dictionary."""
        report = TemplateCompatibilityReport("template.pptx")
        
        report.add_issue(TemplateCompatibilityIssue("error", "placeholder", "Missing"))
        report.add_issue(TemplateCompatibilityIssue("warning", "color", "Poor contrast"))
        report.add_passed_check("Font check passed")
        report.metadata = {"total_layouts": 5}
        
        report_dict = report.to_dict()
        
        assert report_dict["template_path"] == "template.pptx"
        assert report_dict["total_issues"] == 2
        assert report_dict["errors"] == 1
        assert report_dict["warnings"] == 1
        assert report_dict["info"] == 0
        assert report_dict["passed_checks"] == 1
        assert len(report_dict["issues"]) == 2
        assert len(report_dict["passed"]) == 1
        assert report_dict["metadata"]["total_layouts"] == 5


class TestTemplateCompatibilityChecker:
    """Test the TemplateCompatibilityChecker class."""
    
    @patch('open_lilli.template_compatibility_checker.TemplateParser')
    def test_checker_initialization(self, mock_parser):
        """Test initializing the compatibility checker."""
        checker = TemplateCompatibilityChecker()
        assert checker is not None
        assert checker.MIN_CONTRAST_NORMAL_TEXT == 4.5
        assert checker.MIN_APCA_LC_BODY == 45.0
    
    @patch('open_lilli.template_compatibility_checker.TemplateParser')
    def test_check_template_success(self, mock_parser_class):
        """Test successful template compatibility check."""
        # Setup mock parser
        mock_parser = Mock()
        mock_parser_class.return_value = mock_parser
        
        # Mock slide layouts with both TITLE and BODY placeholders
        mock_layout = Mock()
        mock_placeholder1 = Mock()
        mock_placeholder1.placeholder_format.type = 1  # TITLE
        mock_placeholder2 = Mock()
        mock_placeholder2.placeholder_format.type = 2  # BODY
        mock_layout.placeholders = [mock_placeholder1, mock_placeholder2]
        
        mock_parser.prs.slide_layouts = [mock_layout]
        mock_parser.list_available_layouts.return_value = ["title", "content"]
        mock_parser.palette = {
            "dk1": "#000000",
            "lt1": "#FFFFFF",
            "acc1": "#0000FF",
            "acc2": "#FF0000"
        }
        mock_parser.template_style = Mock()
        mock_parser.template_style.theme_fonts = {"major": "Calibri", "minor": "Arial"}
        mock_parser.template_style.master_font = Mock(name="Calibri")
        mock_parser.template_style.placeholder_styles = {}
        mock_parser.get_slide_size.return_value = (9144000, 5143500)  # 10" x 5.625"
        mock_parser.get_layout_type_by_id.return_value = "title"
        
        checker = TemplateCompatibilityChecker()
        report = checker.check_template("template.pptx")
        
        assert report.template_path == "template.pptx"
        assert not report.has_errors()  # Should pass basic checks
        assert len(report.passed_checks) > 0
    
    @patch('open_lilli.template_compatibility_checker.TemplateParser')
    def test_check_placeholder_coverage(self, mock_parser_class):
        """Test checking for required placeholder types."""
        mock_parser = Mock()
        mock_parser_class.return_value = mock_parser
        
        # Mock layout with no placeholders
        mock_layout = Mock()
        mock_layout.placeholders = []
        
        mock_parser.prs.slide_layouts = [mock_layout]
        mock_parser.get_layout_type_by_id.return_value = "content"
        
        checker = TemplateCompatibilityChecker()
        report = TemplateCompatibilityReport("template.pptx")
        
        checker._check_placeholder_coverage(mock_parser, report, strict_mode=False)
        
        # Should have errors for missing essential placeholders
        assert report.has_errors()
        errors = report.get_issues_by_severity("error")
        assert any("TITLE" in issue.message for issue in errors)
        assert any("BODY" in issue.message for issue in errors)
    
    def test_is_valid_hex_color(self):
        """Test hex color validation."""
        checker = TemplateCompatibilityChecker()
        
        assert checker._is_valid_hex_color("#FFFFFF")
        assert checker._is_valid_hex_color("#000000")
        assert checker._is_valid_hex_color("#ABC")
        assert checker._is_valid_hex_color("#123456")
        
        assert not checker._is_valid_hex_color("FFFFFF")  # Missing #
        assert not checker._is_valid_hex_color("#GGGGGG")  # Invalid hex
        assert not checker._is_valid_hex_color("#12345")  # Wrong length
        assert not checker._is_valid_hex_color("")  # Empty
    
    def test_hex_to_rgb(self):
        """Test hex to RGB conversion."""
        checker = TemplateCompatibilityChecker()
        
        assert checker._hex_to_rgb("#FFFFFF") == (255, 255, 255)
        assert checker._hex_to_rgb("#000000") == (0, 0, 0)
        assert checker._hex_to_rgb("#FF0000") == (255, 0, 0)
        assert checker._hex_to_rgb("#00FF00") == (0, 255, 0)
        assert checker._hex_to_rgb("#0000FF") == (0, 0, 255)
        assert checker._hex_to_rgb("#ABC") == (170, 187, 204)  # Short form
    
    def test_calculate_contrast_ratio(self):
        """Test WCAG contrast ratio calculation."""
        checker = TemplateCompatibilityChecker()
        
        # Black on white should have maximum contrast (21:1)
        ratio = checker._calculate_contrast_ratio("#000000", "#FFFFFF")
        assert ratio > 20
        
        # White on white should have minimum contrast (1:1)
        ratio = checker._calculate_contrast_ratio("#FFFFFF", "#FFFFFF")
        assert abs(ratio - 1.0) < 0.1
        
        # Gray on white should have moderate contrast
        ratio = checker._calculate_contrast_ratio("#808080", "#FFFFFF")
        assert 3 < ratio < 6
    
    def test_calculate_apca_lc(self):
        """Test APCA Lc calculation."""
        checker = TemplateCompatibilityChecker()
        
        # Dark text on light background (positive Lc)
        lc = checker._calculate_apca_lc("#000000", "#FFFFFF")
        assert lc > 100  # Should be around 106
        
        # Light text on dark background (negative Lc)
        lc = checker._calculate_apca_lc("#FFFFFF", "#000000")
        assert lc < -100  # Should be around -108
        
        # Same color should have zero contrast
        lc = checker._calculate_apca_lc("#808080", "#808080")
        assert abs(lc) < 1
    
    @patch('open_lilli.template_compatibility_checker.TemplateParser')
    def test_abort_or_warn(self, mock_parser_class):
        """Test abort_or_warn decision logic."""
        checker = TemplateCompatibilityChecker()
        
        # Report with no issues - should proceed
        report = TemplateCompatibilityReport("template.pptx")
        assert checker.abort_or_warn(report, abort_on_errors=True)
        
        # Report with warnings only - should proceed
        report.add_issue(TemplateCompatibilityIssue("warning", "color", "Warning"))
        assert checker.abort_or_warn(report, abort_on_errors=True)
        
        # Report with errors and abort_on_errors=True - should abort
        report.add_issue(TemplateCompatibilityIssue("error", "placeholder", "Error"))
        assert not checker.abort_or_warn(report, abort_on_errors=True)
        
        # Report with errors but abort_on_errors=False - should proceed
        assert checker.abort_or_warn(report, abort_on_errors=False)
    
    @patch('open_lilli.template_compatibility_checker.TemplateParser')
    def test_check_color_scheme(self, mock_parser_class):
        """Test color scheme validation."""
        mock_parser = Mock()
        mock_parser_class.return_value = mock_parser
        
        checker = TemplateCompatibilityChecker()
        report = TemplateCompatibilityReport("template.pptx")
        
        # Test with missing required colors
        mock_parser.palette = {"dk1": "#000000"}  # Missing lt1, acc1, acc2
        
        checker._check_color_scheme(mock_parser, report, strict_mode=False)
        
        assert report.has_errors()
        errors = report.get_issues_by_severity("error")
        assert any("lt1" in issue.message for issue in errors)
        assert any("acc1" in issue.message for issue in errors)
        
        # Test with invalid color format
        report2 = TemplateCompatibilityReport("template.pptx")
        mock_parser.palette = {
            "dk1": "000000",  # Missing #
            "lt1": "#FFFFFF",
            "acc1": "#0000FF",
            "acc2": "#FF0000"
        }
        
        checker._check_color_scheme(mock_parser, report2, strict_mode=False)
        
        warnings = report2.get_issues_by_severity("warning")
        assert any("Invalid color format" in issue.message for issue in warnings)
    
    @patch('open_lilli.template_compatibility_checker.TemplateParser')
    def test_check_font_availability(self, mock_parser_class):
        """Test font availability checking."""
        mock_parser = Mock()
        mock_parser_class.return_value = mock_parser
        
        checker = TemplateCompatibilityChecker()
        report = TemplateCompatibilityReport("template.pptx")
        
        # Test with no fonts defined
        mock_parser.template_style = Mock()
        mock_parser.template_style.theme_fonts = {}
        mock_parser.template_style.master_font = None
        mock_parser.template_style.placeholder_styles = {}
        
        checker._check_font_availability(mock_parser, report, strict_mode=False)
        
        warnings = report.get_issues_by_severity("warning")
        assert any("No theme fonts" in issue.message for issue in warnings)
        
        info = report.get_issues_by_severity("info")
        assert any("No master font" in issue.message for issue in info)