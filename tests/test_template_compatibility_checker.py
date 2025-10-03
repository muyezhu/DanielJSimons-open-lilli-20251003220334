import unittest
from unittest.mock import MagicMock, PropertyMock

from open_lilli.models import QualityGates, DesignPattern
from open_lilli.template_parser import TemplateParser
from open_lilli.template_compatibility_checker import TemplateCompatibilityChecker
from open_lilli.template_intelligence_engine import TemplateIntelligenceEngine


class TestTemplateCompatibilityChecker(unittest.TestCase):

    def setUp(self):
        """Set up a mock TemplateParser and QualityGates for testing."""
        self.mock_parser = MagicMock(spec=TemplateParser)
        self.mock_quality_gates = QualityGates()
        
        # Default mock for template_style to avoid unintended failures
        self.mock_template_style = MagicMock()
        mock_font = MagicMock()
        mock_font.name = "Calibri"
        type(self.mock_template_style).master_font = PropertyMock(return_value=mock_font)
        type(self.mock_template_style).placeholder_styles = PropertyMock(return_value={})
        type(self.mock_parser).template_style = PropertyMock(return_value=self.mock_template_style)


    def test_run_checks_pass(self):
        """Test that a compliant template passes all checks."""
        # Configure the mock parser for a compliant template
        type(self.mock_parser).template_path = PropertyMock(return_value="dummy/path/good_template.pptx")
        self.mock_parser.list_available_layouts.return_value = ["title", "content", "section", "two_column"]
        
        checker = TemplateCompatibilityChecker(self.mock_parser, self.mock_quality_gates)
        result = checker.run_checks()
        
        self.assertEqual(result.status, "pass")
        self.assertEqual(len(result.issues), 0)

    def test_check_missing_layouts(self):
        """Test that missing essential layouts are detected."""
        type(self.mock_parser).template_path = PropertyMock(return_value="dummy/path/bad_template.pptx")
        self.mock_parser.list_available_layouts.return_value = ["title", "content"] # Missing 'section' and 'two_column'

        checker = TemplateCompatibilityChecker(self.mock_parser, self.mock_quality_gates)
        result = checker.run_checks()

        self.assertEqual(result.status, "fail")
        self.assertEqual(len(result.issues), 2)
        self.assertTrue(any(issue.check_id == "missing_layout" and "'section'" in issue.message for issue in result.issues))
        self.assertTrue(any(issue.check_id == "missing_layout" and "'two_column'" in issue.message for issue in result.issues))


class TestTemplateIntelligenceEngine(unittest.TestCase):

    def setUp(self):
        """Set up a mock TemplateParser for testing."""
        self.mock_parser = MagicMock(spec=TemplateParser)
        # Mocking prs.slide_layouts which is an iterable
        self.mock_parser.prs = MagicMock()
        type(self.mock_parser).template_path = PropertyMock(return_value="dummy/path/template.pptx")

    def test_analyze_template_minimalist(self):
        """Test classification of a minimalist template."""
        # Configure mock for a minimalist style
        mock_layout = MagicMock()
        mock_layout.name = "content"
        mock_layout.placeholders = [1, 2]
        self.mock_parser.prs.slide_layouts = [mock_layout]
        
        type(self.mock_parser).palette = PropertyMock(return_value={'acc1': '#123456'})
        mock_template_style = MagicMock()
        
        mock_font = MagicMock()
        mock_font.name = "Calibri"
        type(mock_template_style).master_font = PropertyMock(return_value=mock_font)
        type(mock_template_style).placeholder_styles = PropertyMock(return_value={})
        type(mock_template_style).theme_fonts = PropertyMock(return_value={'major': 'Calibri', 'minor': 'Calibri'})
        self.mock_parser.get_template_style.return_value = mock_template_style

        engine = TemplateIntelligenceEngine(self.mock_parser)
        design_pattern = engine.analyze_template()

        self.assertEqual(design_pattern.style_name, "minimalist")

    def test_analyze_template_corporate(self):
        """Test classification of a corporate template."""
        # Configure mock for a corporate style
        mock_layout = MagicMock()
        mock_layout.name = "content"
        mock_layout.placeholders = [1, 2, 3]
        self.mock_parser.prs.slide_layouts = [mock_layout]

        type(self.mock_parser).palette = PropertyMock(return_value={f'acc{i}': '#123456' for i in range(6)})
        mock_template_style = MagicMock()
        
        mock_master_font = MagicMock()
        mock_master_font.name = "Times New Roman"
        type(mock_template_style).master_font = PropertyMock(return_value=mock_master_font)
        
        mock_placeholder_font1 = MagicMock()
        mock_placeholder_font1.name = "Georgia"
        mock_placeholder_font2 = MagicMock()
        mock_placeholder_font2.name = "Times New Roman"

        type(mock_template_style).placeholder_styles = PropertyMock(return_value={
            1: MagicMock(default_font=mock_placeholder_font1),
            2: MagicMock(default_font=mock_placeholder_font2)
        })
        type(mock_template_style).theme_fonts = PropertyMock(return_value={'major': 'Times New Roman', 'minor': 'Georgia'})
        self.mock_parser.get_template_style.return_value = mock_template_style

        engine = TemplateIntelligenceEngine(self.mock_parser)
        design_pattern = engine.analyze_template()

        self.assertEqual(design_pattern.style_name, "corporate")


if __name__ == '__main__':
    unittest.main()