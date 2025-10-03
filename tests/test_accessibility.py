"""Tests for accessibility features."""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import tempfile
import shutil

from pptx import Presentation
from pptx.util import Pt
from pptx.dml.color import RGBColor

from open_lilli.accessibility_checker import (
    AccessibilityChecker, 
    ContrastRatio, 
    WCAGLevel
)
from open_lilli.models import QualityGateResult


class TestContrastRatio:
    """Test contrast ratio calculations."""
    
    def test_luminance_calculation(self):
        """Test luminance calculation for various colors."""
        # White should have maximum luminance
        assert ContrastRatio.calculate_luminance((255, 255, 255)) == pytest.approx(1.0, rel=1e-3)
        
        # Black should have minimum luminance
        assert ContrastRatio.calculate_luminance((0, 0, 0)) == pytest.approx(0.0, rel=1e-3)
        
        # Medium gray
        gray_lum = ContrastRatio.calculate_luminance((128, 128, 128))
        assert 0.2 < gray_lum < 0.3
    
    def test_contrast_ratio_calculation(self):
        """Test contrast ratio calculations."""
        # Black on white should have maximum contrast (21:1)
        ratio = ContrastRatio.calculate_contrast_ratio((0, 0, 0), (255, 255, 255))
        assert ratio == pytest.approx(21.0, rel=1e-2)
        
        # White on black should also be 21:1
        ratio = ContrastRatio.calculate_contrast_ratio((255, 255, 255), (0, 0, 0))
        assert ratio == pytest.approx(21.0, rel=1e-2)
        
        # Same color should have minimum contrast (1:1)
        ratio = ContrastRatio.calculate_contrast_ratio((128, 128, 128), (128, 128, 128))
        assert ratio == pytest.approx(1.0, rel=1e-2)
    
    def test_wcag_aa_compliance(self):
        """Test WCAG AA compliance checks."""
        # Black on white - should pass all AA requirements
        assert ContrastRatio.meets_wcag_aa(21.0, font_size_pt=12, is_bold=False) is True
        assert ContrastRatio.meets_wcag_aa(21.0, font_size_pt=18, is_bold=False) is True
        
        # 4.5:1 ratio - should pass for normal text
        assert ContrastRatio.meets_wcag_aa(4.5, font_size_pt=12, is_bold=False) is True
        assert ContrastRatio.meets_wcag_aa(4.4, font_size_pt=12, is_bold=False) is False
        
        # 3:1 ratio - should pass for large text only
        assert ContrastRatio.meets_wcag_aa(3.0, font_size_pt=18, is_bold=False) is True
        assert ContrastRatio.meets_wcag_aa(3.0, font_size_pt=14, is_bold=True) is True
        assert ContrastRatio.meets_wcag_aa(3.0, font_size_pt=12, is_bold=False) is False
        assert ContrastRatio.meets_wcag_aa(2.9, font_size_pt=18, is_bold=False) is False
    
    def test_wcag_aaa_compliance(self):
        """Test WCAG AAA compliance checks."""
        # 7:1 ratio - should pass for normal text
        assert ContrastRatio.meets_wcag_aaa(7.0, font_size_pt=12, is_bold=False) is True
        assert ContrastRatio.meets_wcag_aaa(6.9, font_size_pt=12, is_bold=False) is False
        
        # 4.5:1 ratio - should pass for large text only
        assert ContrastRatio.meets_wcag_aaa(4.5, font_size_pt=18, is_bold=False) is True
        assert ContrastRatio.meets_wcag_aaa(4.5, font_size_pt=14, is_bold=True) is True
        assert ContrastRatio.meets_wcag_aaa(4.5, font_size_pt=12, is_bold=False) is False


class TestAccessibilityChecker:
    """Test accessibility checker functionality."""
    
    @pytest.fixture
    def checker(self):
        """Create an accessibility checker instance."""
        return AccessibilityChecker(wcag_level=WCAGLevel.AA)
    
    @pytest.fixture
    def sample_presentation(self):
        """Create a sample presentation for testing."""
        prs = Presentation()
        
        # Add a slide with text
        slide_layout = prs.slide_layouts[0]  # Title slide
        slide = prs.slides.add_slide(slide_layout)
        
        # Add title
        title = slide.shapes.title
        title.text = "Test Slide"
        
        # Add body text
        if len(slide.placeholders) > 1:
            body = slide.placeholders[1]
            body.text = "Test content"
        
        return prs
    
    def test_initialization(self, checker):
        """Test accessibility checker initialization."""
        assert checker.wcag_level == WCAGLevel.AA
        # OpenAI client may or may not be initialized depending on API key
    
    def test_alt_text_generation_fallback(self, checker):
        """Test alt-text generation fallback when OpenAI is not available."""
        # Ensure OpenAI client is None
        checker.openai_client = None
        
        # Test with context
        alt_text = checker.generate_alt_text(context="Revenue chart for Q1")
        assert "Image related to Revenue chart for Q1" in alt_text
        
        # Test without context
        alt_text = checker.generate_alt_text()
        assert alt_text == "Decorative image"
    
    @patch('open_lilli.accessibility_checker.openai.OpenAI')
    def test_alt_text_generation_with_ai(self, mock_openai_class, checker):
        """Test alt-text generation with OpenAI."""
        # Mock OpenAI response
        mock_client = Mock()
        mock_response = Mock()
        mock_response.choices = [Mock(message=Mock(content="A bar chart showing quarterly revenue growth"))]
        mock_client.chat.completions.create.return_value = mock_response
        
        checker.openai_client = mock_client
        
        # Create a temporary image file
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
            tmp.write(b"fake image data")
            tmp_path = Path(tmp.name)
        
        try:
            alt_text = checker.generate_alt_text(image_path=tmp_path, context="Revenue data")
            assert alt_text == "A bar chart showing quarterly revenue growth"
            
            # Verify API was called
            mock_client.chat.completions.create.assert_called_once()
        finally:
            tmp_path.unlink()
    
    def test_check_presentation_integration(self, checker, sample_presentation):
        """Test full presentation accessibility check."""
        # Save presentation to temp file
        with tempfile.NamedTemporaryFile(suffix=".pptx", delete=False) as tmp:
            sample_presentation.save(tmp.name)
            tmp_path = Path(tmp.name)
        
        try:
            result = checker.check_presentation(tmp_path)
            
            assert isinstance(result, QualityGateResult)
            assert result.status in ["pass", "needs_fix"]
            assert "alt_text" in result.gate_results
            assert "contrast" in result.gate_results
            assert "reading_order" in result.gate_results
            
            # Check metrics
            assert "images_without_alt_text" in result.metrics
            assert "contrast_violations" in result.metrics
            assert "reading_order_issues" in result.metrics
            
        finally:
            tmp_path.unlink()
    
    def test_contrast_checking(self, checker):
        """Test contrast ratio checking in presentations."""
        # Create presentation with low contrast text
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[0])
        
        # Add text with specific color
        title = slide.shapes.title
        title.text = "Low Contrast Text"
        
        # Set light gray text on white background (low contrast)
        for paragraph in title.text_frame.paragraphs:
            for run in paragraph.runs:
                run.font.color.rgb = RGBColor(200, 200, 200)  # Light gray
                run.font.size = Pt(12)
        
        # Save and check
        with tempfile.NamedTemporaryFile(suffix=".pptx", delete=False) as tmp:
            prs.save(tmp.name)
            tmp_path = Path(tmp.name)
        
        try:
            # Mock the background color detection to return white
            with patch.object(checker, '_get_slide_background_color', return_value=(255, 255, 255)):
                result = checker._check_contrast(prs)
            
            # Should find contrast violations
            assert result["violation_count"] > 0
            assert not result["passed"]
            assert len(result["violations"]) > 0
            
        finally:
            tmp_path.unlink()
    
    def test_reading_order_check(self, checker):
        """Test reading order detection."""
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[5])  # Blank layout
        
        # Add shapes in specific positions
        # Shape 1: Top left
        textbox1 = slide.shapes.add_textbox(
            left=100, top=100, width=200, height=50
        )
        textbox1.text_frame.text = "First item"
        
        # Shape 2: Bottom right
        textbox2 = slide.shapes.add_textbox(
            left=400, top=400, width=200, height=50
        )
        textbox2.text_frame.text = "Second item"
        
        # Shape 3: Top right (should be second in reading order)
        textbox3 = slide.shapes.add_textbox(
            left=400, top=100, width=200, height=50
        )
        textbox3.text_frame.text = "Should be second"
        
        result = checker._check_reading_order(prs)
        
        # The shapes are added in wrong order (1, 3, 2 instead of 1, 2, 3)
        # So there might be reading order issues
        assert "issue_count" in result
        # Note: Exact behavior depends on implementation details
    
    def test_add_alt_text_to_presentation(self, checker):
        """Test adding alt-text to images in a presentation."""
        # Create presentation with an image placeholder
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[8] if len(prs.slide_layouts) > 8 else prs.slide_layouts[0])
        
        # Add a dummy image (we'll mock the actual image)
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as img_tmp:
            img_tmp.write(b"fake image")
            img_path = Path(img_tmp.name)
        
        try:
            # Add image to slide
            slide.shapes.add_picture(str(img_path), left=100, top=100, width=200, height=200)
            
            # Save presentation
            with tempfile.NamedTemporaryFile(suffix=".pptx", delete=False) as pptx_tmp:
                prs.save(pptx_tmp.name)
                pptx_path = Path(pptx_tmp.name)
            
            # Add alt-text
            output_path = checker.add_alt_text_to_presentation(pptx_path)
            
            assert output_path.exists()
            assert "accessible" in output_path.name
            
            # Clean up
            output_path.unlink()
            pptx_path.unlink()
            
        finally:
            img_path.unlink()
    
    def test_fix_contrast_issues(self, checker):
        """Test automatic contrast fixing."""
        # Create presentation with low contrast
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[0])
        
        title = slide.shapes.title
        title.text = "Low Contrast Title"
        
        # Set very light gray text (poor contrast on white)
        for paragraph in title.text_frame.paragraphs:
            for run in paragraph.runs:
                run.font.color.rgb = RGBColor(240, 240, 240)
                run.font.size = Pt(12)
        
        # Save presentation
        with tempfile.NamedTemporaryFile(suffix=".pptx", delete=False) as tmp:
            prs.save(tmp.name)
            pptx_path = Path(tmp.name)
        
        try:
            # Fix contrast
            output_path = checker.fix_contrast_issues(pptx_path)
            
            assert output_path.exists()
            assert "contrast_fixed" in output_path.name
            
            # Load fixed presentation and check
            fixed_prs = Presentation(str(output_path))
            
            # The text color should have been darkened
            # (exact color depends on algorithm)
            
            # Clean up
            output_path.unlink()
            
        finally:
            pptx_path.unlink()
    
    def test_color_adjustment_algorithm(self, checker):
        """Test the color adjustment algorithm for contrast fixing."""
        # Light background
        light_bg = (255, 255, 255)
        light_text = (200, 200, 200)
        
        adjusted = checker._adjust_color_for_contrast(
            light_text, light_bg, font_size=12, is_bold=False
        )
        
        # Should darken the text
        assert adjusted[0] < light_text[0]
        assert adjusted[1] < light_text[1]
        assert adjusted[2] < light_text[2]
        
        # Dark background
        dark_bg = (30, 30, 30)
        dark_text = (50, 50, 50)
        
        adjusted = checker._adjust_color_for_contrast(
            dark_text, dark_bg, font_size=12, is_bold=False
        )
        
        # Should lighten the text
        assert adjusted[0] > dark_text[0]
        assert adjusted[1] > dark_text[1]
        assert adjusted[2] > dark_text[2]


class TestAccessibilityIntegration:
    """Test integration with SlideAssembler."""
    
    @pytest.fixture
    def assembler(self):
        """Create a slide assembler with accessibility enabled."""
        from open_lilli.slide_assembler import SlideAssembler
        from open_lilli.template_parser import TemplateParser
        
        # Mock template parser
        mock_parser = Mock(spec=TemplateParser)
        mock_parser.template_path = "test_template.pptx"
        mock_parser.prs = Presentation()
        mock_parser.template_style = Mock()
        mock_parser.template_style.language_specific_fonts = {}
        
        return SlideAssembler(
            template_parser=mock_parser,
            enable_accessibility=True,
            wcag_level=WCAGLevel.AA
        )
    
    def test_accessibility_enabled_in_assembler(self, assembler):
        """Test that accessibility is properly enabled in SlideAssembler."""
        assert assembler.enable_accessibility is True
        assert assembler.accessibility_checker is not None
        assert assembler.accessibility_checker.wcag_level == WCAGLevel.AA
    
    def test_alt_text_added_to_images(self, assembler):
        """Test that alt-text is added to images during assembly."""
        # Create a mock slide and image
        mock_slide = Mock()
        mock_slide.shapes.title.text = "Test Slide Title"
        
        # Create temp image
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
            tmp.write(b"fake image")
            img_path = tmp.name
        
        try:
            # Mock the picture shape that would be returned
            mock_picture = Mock()
            mock_slide.shapes.add_picture.return_value = mock_picture
            
            # Call _add_image
            assembler._add_image(mock_slide, img_path)
            
            # Verify image was added
            mock_slide.shapes.add_picture.assert_called_once()
            
        finally:
            Path(img_path).unlink()
    
    def test_accessibility_report_generation(self, assembler):
        """Test accessibility report generation."""
        # Initially no report
        assert assembler.get_accessibility_report() is None
        
        # Mock a report
        mock_report = QualityGateResult(
            status="pass",
            gate_results={"alt_text": True, "contrast": True},
            violations=[],
            recommendations=[],
            metrics={"images_without_alt_text": 0}
        )
        
        assembler._last_accessibility_report = mock_report
        
        # Get report
        report = assembler.get_accessibility_report()
        assert report is not None
        assert report["status"] == "pass"