"""Tests for template intelligence engine (T-102)."""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from open_lilli.template_intelligence_engine import (
    TemplateIntelligenceEngine,
    DesignPattern,
    DesignPatternAnalysis,
    TemplateCharacteristics
)


class TestDesignPatternAnalysis:
    """Test the DesignPatternAnalysis class."""
    
    def test_analysis_creation(self):
        """Test creating a design pattern analysis."""
        analysis = DesignPatternAnalysis(
            primary_pattern=DesignPattern.MINIMALIST,
            confidence=0.85,
            secondary_patterns=[DesignPattern.MODERN],
            characteristics={"test": "value"}
        )
        
        assert analysis.primary_pattern == DesignPattern.MINIMALIST
        assert analysis.confidence == 0.85
        assert DesignPattern.MODERN in analysis.secondary_patterns
        assert analysis.characteristics["test"] == "value"
    
    def test_analysis_to_dict(self):
        """Test converting analysis to dictionary."""
        analysis = DesignPatternAnalysis(
            primary_pattern=DesignPattern.CORPORATE,
            confidence=0.75,
            secondary_patterns=[DesignPattern.MODERN, DesignPattern.BOLD],
            characteristics={"visual_hierarchy": {"title_prominence": 0.8}}
        )
        
        result = analysis.to_dict()
        
        assert result["primary_pattern"] == "corporate"
        assert result["confidence"] == 0.75
        assert "modern" in result["secondary_patterns"]
        assert "bold" in result["secondary_patterns"]
        assert result["characteristics"]["visual_hierarchy"]["title_prominence"] == 0.8
    
    def test_analysis_repr(self):
        """Test string representation of analysis."""
        analysis = DesignPatternAnalysis(
            primary_pattern=DesignPattern.CREATIVE,
            confidence=0.9,
            secondary_patterns=[DesignPattern.PLAYFUL]
        )
        
        repr_str = repr(analysis)
        assert "creative" in repr_str
        assert "0.90" in repr_str
        assert "playful" in repr_str


class TestTemplateCharacteristics:
    """Test the TemplateCharacteristics class."""
    
    def test_characteristics_initialization(self):
        """Test initializing template characteristics."""
        chars = TemplateCharacteristics()
        
        # Check visual hierarchy
        assert "title_prominence" in chars.visual_hierarchy
        assert "content_density" in chars.visual_hierarchy
        assert "white_space_ratio" in chars.visual_hierarchy
        assert "layout_complexity" in chars.visual_hierarchy
        
        # Check spacing preferences
        assert "margin_size" in chars.spacing_prefs
        assert "line_spacing" in chars.spacing_prefs
        assert "bullet_spacing" in chars.spacing_prefs
        assert "element_padding" in chars.spacing_prefs
        
        # Check color usage
        assert "color_count" in chars.color_usage
        assert "vibrancy" in chars.color_usage
        assert "contrast_level" in chars.color_usage
        assert "monochrome" in chars.color_usage
        
        # Check typography
        assert "font_variety" in chars.typography
        assert "font_style" in chars.typography
        assert "font_weight_range" in chars.typography
        assert "decorative_fonts" in chars.typography
        
        # Check layout patterns
        assert "grid_based" in chars.layout_patterns
        assert "asymmetric" in chars.layout_patterns
        assert "multi_column" in chars.layout_patterns
        assert "image_heavy" in chars.layout_patterns
        
        # Check content hints
        assert "optimal_bullet_count" in chars.content_hints
        assert "optimal_word_count" in chars.content_hints
        assert "supports_hierarchy" in chars.content_hints
        assert "supports_visuals" in chars.content_hints


class TestTemplateIntelligenceEngine:
    """Test the TemplateIntelligenceEngine class."""
    
    def test_engine_initialization(self):
        """Test initializing the intelligence engine."""
        engine = TemplateIntelligenceEngine()
        assert engine is not None
    
    @patch('open_lilli.template_intelligence_engine.TemplateParser')
    def test_analyze_template_minimalist(self, mock_parser_class):
        """Test analyzing a minimalist template."""
        # Setup mock parser
        mock_parser = Mock()
        mock_parser_class.return_value = mock_parser
        
        # Mock minimalist characteristics
        self._setup_minimalist_template(mock_parser)
        
        engine = TemplateIntelligenceEngine()
        analysis = engine.analyze_template("template.pptx")
        
        assert analysis.primary_pattern == DesignPattern.MINIMALIST
        assert analysis.confidence > 0.5
        assert "visual_hierarchy" in analysis.characteristics
        assert "content_hints" in analysis.characteristics
    
    @patch('open_lilli.template_intelligence_engine.TemplateParser')
    def test_analyze_template_corporate(self, mock_parser_class):
        """Test analyzing a corporate template."""
        # Setup mock parser
        mock_parser = Mock()
        mock_parser_class.return_value = mock_parser
        
        # Mock corporate characteristics
        self._setup_corporate_template(mock_parser)
        
        engine = TemplateIntelligenceEngine()
        analysis = engine.analyze_template("template.pptx")
        
        assert analysis.primary_pattern == DesignPattern.CORPORATE
        assert analysis.confidence > 0.5
    
    @patch('open_lilli.template_intelligence_engine.TemplateParser')
    def test_analyze_template_academic(self, mock_parser_class):
        """Test analyzing an academic template."""
        # Setup mock parser
        mock_parser = Mock()
        mock_parser_class.return_value = mock_parser
        
        # Mock academic characteristics
        self._setup_academic_template(mock_parser)
        
        engine = TemplateIntelligenceEngine()
        analysis = engine.analyze_template("template.pptx")
        
        assert analysis.primary_pattern == DesignPattern.ACADEMIC
        assert analysis.confidence > 0.5
    
    @patch('open_lilli.template_intelligence_engine.TemplateParser')
    def test_get_design_pattern(self, mock_parser_class):
        """Test simple interface to get design pattern."""
        mock_parser = Mock()
        mock_parser_class.return_value = mock_parser
        
        self._setup_minimalist_template(mock_parser)
        
        engine = TemplateIntelligenceEngine()
        pattern = engine.get_design_pattern("template.pptx")
        
        assert pattern == DesignPattern.MINIMALIST
    
    @patch('open_lilli.template_intelligence_engine.TemplateParser')
    def test_get_content_optimization_hints(self, mock_parser_class):
        """Test getting content optimization hints."""
        mock_parser = Mock()
        mock_parser_class.return_value = mock_parser
        
        self._setup_minimalist_template(mock_parser)
        
        engine = TemplateIntelligenceEngine()
        hints = engine.get_content_optimization_hints("template.pptx")
        
        assert "optimal_bullet_count" in hints
        assert "optimal_word_count" in hints
        assert "supports_hierarchy" in hints
        assert "supports_visuals" in hints
        assert hints["optimal_bullet_count"] == 3  # Minimalist should have fewer bullets
    
    def test_hex_to_rgb(self):
        """Test hex to RGB conversion."""
        engine = TemplateIntelligenceEngine()
        
        assert engine._hex_to_rgb("#FFFFFF") == (255, 255, 255)
        assert engine._hex_to_rgb("#000000") == (0, 0, 0)
        assert engine._hex_to_rgb("#FF0000") == (255, 0, 0)
        assert engine._hex_to_rgb("#ABC") == (170, 187, 204)
    
    @patch('open_lilli.template_intelligence_engine.TemplateParser')
    def test_analyze_visual_hierarchy(self, mock_parser_class):
        """Test visual hierarchy analysis."""
        mock_parser = Mock()
        mock_parser_class.return_value = mock_parser
        
        # Setup mock data
        mock_parser.prs.slide_width = 9144000
        mock_parser.prs.slide_height = 5143500
        
        # Mock placeholder styles
        title_style = Mock()
        title_style.placeholder_type = 1  # TITLE
        title_style.default_font = Mock(size=24)
        
        body_style = Mock()
        body_style.placeholder_type = 2  # BODY
        body_style.default_font = Mock(size=12)
        
        mock_parser.template_style.placeholder_styles = {
            1: title_style,
            2: body_style
        }
        
        # Mock layout with placeholders
        mock_placeholder = Mock()
        mock_placeholder.width = 4572000  # Half slide width
        mock_placeholder.height = 2571750  # Half slide height
        mock_placeholder.left = 0
        mock_placeholder.top = 0
        
        mock_layout = Mock()
        mock_layout.placeholders = [mock_placeholder]
        mock_parser.prs.slide_layouts = [mock_layout]
        
        engine = TemplateIntelligenceEngine()
        hierarchy = engine._analyze_visual_hierarchy(mock_parser)
        
        assert "title_prominence" in hierarchy
        assert hierarchy["title_prominence"] > 0.5  # Title is 2x body size
        assert "white_space_ratio" in hierarchy
        assert hierarchy["white_space_ratio"] > 0.5  # Placeholder takes 25% of slide
    
    @patch('open_lilli.template_intelligence_engine.TemplateParser')
    def test_analyze_color_usage(self, mock_parser_class):
        """Test color usage analysis."""
        mock_parser = Mock()
        mock_parser_class.return_value = mock_parser
        
        # Monochrome palette
        mock_parser.palette = {
            "dk1": "#000000",
            "lt1": "#FFFFFF",
            "acc1": "#808080",
            "acc2": "#C0C0C0"
        }
        
        engine = TemplateIntelligenceEngine()
        color_usage = engine._analyze_color_usage(mock_parser)
        
        assert color_usage["color_count"] == 4
        assert color_usage["monochrome"] == True
        assert color_usage["vibrancy"] == "muted"
        
        # Vibrant palette
        mock_parser.palette = {
            "dk1": "#000000",
            "lt1": "#FFFFFF",
            "acc1": "#FF0000",  # Pure red
            "acc2": "#00FF00"   # Pure green
        }
        
        color_usage = engine._analyze_color_usage(mock_parser)
        assert color_usage["vibrancy"] == "vibrant"
        assert color_usage["monochrome"] == False
    
    @patch('open_lilli.template_intelligence_engine.TemplateParser')
    def test_analyze_typography(self, mock_parser_class):
        """Test typography analysis."""
        mock_parser = Mock()
        mock_parser_class.return_value = mock_parser
        
        # Sans-serif fonts
        mock_parser.template_style = Mock()
        mock_parser.template_style.theme_fonts = {
            "major": "Calibri",
            "minor": "Arial"
        }
        
        # Mock placeholder styles
        ph_style = Mock()
        ph_style.default_font = Mock(name="Calibri", weight="normal")
        mock_parser.template_style.placeholder_styles = {1: ph_style}
        
        engine = TemplateIntelligenceEngine()
        typography = engine._analyze_typography(mock_parser)
        
        assert typography["font_variety"] == 2
        assert typography["font_style"] == "sans-serif"
        assert typography["decorative_fonts"] == False
        
        # Mixed fonts with decorative
        mock_parser.template_style.theme_fonts = {
            "major": "Times New Roman",
            "minor": "Comic Sans MS"
        }
        
        typography = engine._analyze_typography(mock_parser)
        assert typography["font_style"] == "mixed"
        assert typography["decorative_fonts"] == True
    
    def _setup_minimalist_template(self, mock_parser):
        """Setup mock parser for minimalist template."""
        # Basic setup
        mock_parser.prs.slide_width = 9144000
        mock_parser.prs.slide_height = 5143500
        
        # Minimalist characteristics: lots of white space, few colors
        mock_placeholder = Mock()
        mock_placeholder.width = 2286000  # 25% of slide
        mock_placeholder.height = 1285875  # 25% of slide
        mock_placeholder.left = 3429000
        mock_placeholder.top = 1928812
        
        mock_layout = Mock()
        mock_layout.placeholders = [mock_placeholder]  # Single placeholder
        mock_parser.prs.slide_layouts = [mock_layout]
        
        # Minimal color palette
        mock_parser.palette = {
            "dk1": "#000000",
            "lt1": "#FFFFFF",
            "acc1": "#808080"
        }
        
        # Simple typography
        mock_parser.template_style = Mock()
        mock_parser.template_style.theme_fonts = {"major": "Helvetica", "minor": "Helvetica"}
        mock_parser.template_style.master_font = Mock(name="Helvetica", size=12)
        
        # Title and body styles
        title_style = Mock()
        title_style.placeholder_type = 1
        title_style.default_font = Mock(size=24)
        
        body_style = Mock()
        body_style.placeholder_type = 2
        body_style.default_font = Mock(size=12)
        
        placeholder_styles_dict = {1: title_style, 2: body_style}
        mock_placeholder_styles = Mock()
        mock_placeholder_styles.__iter__ = Mock(return_value=iter(placeholder_styles_dict))
        mock_placeholder_styles.__getitem__ = Mock(side_effect=placeholder_styles_dict.__getitem__)
        mock_placeholder_styles.values = Mock(return_value=placeholder_styles_dict.values())
        mock_parser.template_style.placeholder_styles = mock_placeholder_styles
        
        # Layout map
        mock_parser.layout_map = {"title": 0, "content": 1}
        mock_parser.get_layout_type_by_id.return_value = "content"
    
    def _setup_corporate_template(self, mock_parser):
        """Setup mock parser for corporate template."""
        # Basic setup
        mock_parser.prs.slide_width = 9144000
        mock_parser.prs.slide_height = 5143500
        
        # Corporate: grid-based, structured
        placeholders = []
        for i in range(3):
            mock_placeholder = Mock()
            mock_placeholder.width = 2743200  # 30% of slide
            mock_placeholder.height = 1714500  # 33% of slide
            mock_placeholder.left = 457200  # Aligned
            mock_placeholder.top = 457200 + (i * 1714500)  # Grid aligned
            placeholders.append(mock_placeholder)
        
        mock_layout = Mock()
        mock_layout.placeholders = placeholders
        mock_parser.prs.slide_layouts = [mock_layout]
        
        # Professional color palette
        mock_parser.palette = {
            "dk1": "#000000",
            "lt1": "#FFFFFF",
            "acc1": "#003366",
            "acc2": "#006699"
        }
        
        # Professional typography
        mock_parser.template_style = Mock()
        mock_parser.template_style.theme_fonts = {"major": "Calibri", "minor": "Arial"}
        mock_parser.template_style.master_font = Mock(name="Calibri", size=14)
        
        # Standard styles
        title_style = Mock()
        title_style.placeholder_type = 1
        title_style.default_font = Mock(size=20, weight="bold")
        
        body_style = Mock()
        body_style.placeholder_type = 2
        body_style.default_font = Mock(size=14, weight="normal")
        
        placeholder_styles_dict = {1: title_style, 2: body_style}
        mock_placeholder_styles = Mock()
        mock_placeholder_styles.__iter__ = Mock(return_value=iter(placeholder_styles_dict))
        mock_placeholder_styles.__getitem__ = Mock(side_effect=placeholder_styles_dict.__getitem__)
        mock_placeholder_styles.values = Mock(return_value=placeholder_styles_dict.values())
        mock_parser.template_style.placeholder_styles = mock_placeholder_styles
        
        # Layout map
        mock_parser.layout_map = {"title": 0, "content": 1, "two_column": 2}
        mock_parser.get_layout_type_by_id.return_value = "content"
    
    def _setup_academic_template(self, mock_parser):
        """Setup mock parser for academic template."""
        # Basic setup
        mock_parser.prs.slide_width = 9144000
        mock_parser.prs.slide_height = 5143500
        
        # Academic: dense content, serif fonts
        mock_placeholder = Mock()
        mock_placeholder.width = 7315200  # 80% of slide
        mock_placeholder.height = 4114800  # 80% of slide
        mock_placeholder.left = 914400
        mock_placeholder.top = 514350
        
        mock_layout = Mock()
        mock_layout.placeholders = [mock_placeholder]  # Large content area
        mock_parser.prs.slide_layouts = [mock_layout]
        
        # Traditional color palette
        mock_parser.palette = {
            "dk1": "#000000",
            "lt1": "#FFFFFF",
            "acc1": "#800000",  # Maroon
            "acc2": "#000080"   # Navy
        }
        
        # Serif typography
        mock_parser.template_style = Mock()
        mock_parser.template_style.theme_fonts = {"major": "Times New Roman", "minor": "Georgia"}
        mock_parser.template_style.master_font = Mock(name="Times New Roman", size=11)
        
        # Dense text styles
        title_style = Mock()
        title_style.placeholder_type = 1
        title_style.default_font = Mock(size=18, weight="bold")
        
        body_style = Mock()
        body_style.placeholder_type = 2
        body_style.default_font = Mock(size=11, weight="normal")
        
        # Multiple bullet levels
        bullet1 = Mock(indent_level=0)
        bullet2 = Mock(indent_level=1)
        bullet3 = Mock(indent_level=2)
        body_style.bullet_styles = [bullet1, bullet2, bullet3]
        
        placeholder_styles_dict = {1: title_style, 2: body_style}
        mock_placeholder_styles = Mock()
        mock_placeholder_styles.__iter__ = Mock(return_value=iter(placeholder_styles_dict))
        mock_placeholder_styles.__getitem__ = Mock(side_effect=placeholder_styles_dict.__getitem__)
        mock_placeholder_styles.values = Mock(return_value=placeholder_styles_dict.values())
        mock_parser.template_style.placeholder_styles = mock_placeholder_styles
        
        # Layout map
        mock_parser.layout_map = {"title": 0, "content": 1}
        mock_parser.get_layout_type_by_id.return_value = "content"