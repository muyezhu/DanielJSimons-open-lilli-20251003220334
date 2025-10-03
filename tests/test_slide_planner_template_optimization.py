"""Tests for slide planner template optimization (T-103)."""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock, PropertyMock

from open_lilli.slide_planner import SlidePlanner
from open_lilli.models import (
    Outline,
    SlidePlan,
    GenerationConfig,
    ContentFitConfig
)
from open_lilli.template_intelligence_engine import DesignPattern, DesignPatternAnalysis


class TestSlidePlannerTemplateOptimization:
    """Test template-aware optimization in SlidePlanner (T-103)."""
    
    @patch('open_lilli.slide_planner.TemplateIntelligenceEngine')
    @patch('open_lilli.slide_planner.ContentFitAnalyzer')
    @patch('open_lilli.slide_planner.SmartContentFitter')
    def test_planner_initialization_with_template_intelligence(
        self,
        mock_smart_fitter_class,
        mock_analyzer_class,
        mock_intelligence_class
    ):
        """Test that SlidePlanner initializes template intelligence."""
        # Setup mocks
        mock_parser = Mock()
        mock_parser.layout_map = {"title": 0, "content": 1}
        mock_parser.template_path = "template.pptx"
        
        mock_intelligence = Mock()
        mock_intelligence_class.return_value = mock_intelligence
        
        mock_analysis = DesignPatternAnalysis(
            primary_pattern=DesignPattern.MINIMALIST,
            confidence=0.85,
            characteristics={"content_hints": {"optimal_bullet_count": 3}}
        )
        mock_intelligence.analyze_template.return_value = mock_analysis
        
        # Create planner
        planner = SlidePlanner(mock_parser)
        
        # Verify template intelligence was initialized and analyzed
        mock_intelligence_class.assert_called_once()
        mock_intelligence.analyze_template.assert_called_once_with("template.pptx")
        assert planner.design_pattern == DesignPattern.MINIMALIST
        assert planner.content_hints["optimal_bullet_count"] == 3
    
    @patch('open_lilli.slide_planner.TemplateIntelligenceEngine')
    @patch('open_lilli.slide_planner.ContentFitAnalyzer')
    @patch('open_lilli.slide_planner.SmartContentFitter')
    def test_adjust_for_minimalist_template(
        self,
        mock_smart_fitter_class,
        mock_analyzer_class,
        mock_intelligence_class
    ):
        """Test adjustments for minimalist template."""
        # Setup mocks
        mock_parser = Mock()
        mock_parser.layout_map = {"title": 0, "content": 1}
        mock_parser.template_path = "template.pptx"
        
        mock_analyzer = Mock()
        mock_config = ContentFitConfig()
        mock_analyzer.config = mock_config
        mock_analyzer_class.return_value = mock_analyzer
        
        mock_intelligence = Mock()
        mock_intelligence_class.return_value = mock_intelligence
        
        mock_analysis = DesignPatternAnalysis(
            primary_pattern=DesignPattern.MINIMALIST,
            confidence=0.9,
            characteristics={"content_hints": {"optimal_bullet_count": 3}}
        )
        mock_intelligence.analyze_template.return_value = mock_analysis
        
        # Create planner
        planner = SlidePlanner(mock_parser)
        
        # Verify minimalist adjustments
        assert mock_config.lines_per_placeholder == 5  # Reduced from default
        assert mock_config.split_threshold == 1.2  # Split earlier
        assert mock_config.font_tune_threshold == 1.05  # Tune font earlier
        
        # Check layout priorities were adjusted
        assert planner.layout_priorities["content"] == ["content", "blank", "section"]
        assert planner.layout_priorities["image"] == ["image", "blank"]
    
    @patch('open_lilli.slide_planner.TemplateIntelligenceEngine')
    @patch('open_lilli.slide_planner.ContentFitAnalyzer')
    @patch('open_lilli.slide_planner.SmartContentFitter')
    def test_adjust_for_academic_template(
        self,
        mock_smart_fitter_class,
        mock_analyzer_class,
        mock_intelligence_class
    ):
        """Test adjustments for academic template."""
        # Setup mocks
        mock_parser = Mock()
        mock_parser.layout_map = {"title": 0, "content": 1}
        mock_parser.template_path = "template.pptx"
        
        mock_analyzer = Mock()
        mock_config = ContentFitConfig()
        mock_analyzer.config = mock_config
        mock_analyzer_class.return_value = mock_analyzer
        
        mock_intelligence = Mock()
        mock_intelligence_class.return_value = mock_intelligence
        
        mock_analysis = DesignPatternAnalysis(
            primary_pattern=DesignPattern.ACADEMIC,
            confidence=0.85,
            characteristics={"content_hints": {"optimal_bullet_count": 7}}
        )
        mock_intelligence.analyze_template.return_value = mock_analysis
        
        # Create planner
        planner = SlidePlanner(mock_parser)
        
        # Verify academic adjustments
        assert mock_config.lines_per_placeholder == 10  # Increased from default
        assert mock_config.split_threshold == 1.8  # Split later
        assert mock_config.font_tune_threshold == 1.2  # More tolerance
    
    @patch('open_lilli.slide_planner.TemplateIntelligenceEngine')
    @patch('open_lilli.slide_planner.ContentFitAnalyzer')
    @patch('open_lilli.slide_planner.SmartContentFitter')
    def test_adjust_for_creative_template(
        self,
        mock_smart_fitter_class,
        mock_analyzer_class,
        mock_intelligence_class
    ):
        """Test adjustments for creative template."""
        # Setup mocks
        mock_parser = Mock()
        mock_parser.layout_map = {"title": 0, "content": 1, "image_content": 2}
        mock_parser.template_path = "template.pptx"
        
        mock_analyzer = Mock()
        mock_config = ContentFitConfig()
        mock_analyzer.config = mock_config
        mock_analyzer_class.return_value = mock_analyzer
        
        mock_intelligence = Mock()
        mock_intelligence_class.return_value = mock_intelligence
        
        mock_analysis = DesignPatternAnalysis(
            primary_pattern=DesignPattern.CREATIVE,
            confidence=0.8,
            characteristics={"content_hints": {"optimal_bullet_count": 4}}
        )
        mock_intelligence.analyze_template.return_value = mock_analysis
        
        # Create planner
        planner = SlidePlanner(mock_parser)
        
        # Verify creative adjustments
        assert mock_config.lines_per_placeholder == 4  # Very limited text
        assert mock_config.split_threshold == 1.1  # Split very early
        assert mock_config.font_tune_threshold == 1.0  # Avoid font tuning
        
        # Check layout priorities favor visual layouts
        assert planner.layout_priorities["content"][0] == "image_content"
        assert planner.layout_priorities["image"] == ["image", "image_content"]
    
    @patch('open_lilli.slide_planner.TemplateIntelligenceEngine')
    @patch('open_lilli.slide_planner.ContentFitAnalyzer')
    @patch('open_lilli.slide_planner.SmartContentFitter')
    @patch('open_lilli.slide_planner.LayoutRecommender')
    def test_template_aware_bullet_splitting(
        self,
        mock_recommender_class,
        mock_smart_fitter_class,
        mock_analyzer_class,
        mock_intelligence_class
    ):
        """Test that bullet splitting uses template-aware thresholds."""
        # Setup mocks
        mock_parser = Mock()
        mock_parser.layout_map = {"title": 0, "content": 1}
        mock_parser.template_path = "template.pptx"
        mock_parser.prs.slide_layouts = [Mock(), Mock()]
        
        mock_intelligence = Mock()
        mock_intelligence_class.return_value = mock_intelligence
        
        # Minimalist template with 3 bullets optimal
        mock_analysis = DesignPatternAnalysis(
            primary_pattern=DesignPattern.MINIMALIST,
            confidence=0.9,
            characteristics={"content_hints": {"optimal_bullet_count": 3}}
        )
        mock_intelligence.analyze_template.return_value = mock_analysis
        
        mock_analyzer = Mock()
        mock_analyzer.config = ContentFitConfig()
        mock_analyzer.analyze_slide_density.return_value = Mock(requires_action=False)
        mock_analyzer.optimize_slide_content.return_value = Mock(
            density_analysis=Mock(requires_action=False),
            font_adjustment=None,
            final_action="no_action",
            modified_slide_plan=None
        )
        mock_analyzer_class.return_value = mock_analyzer
        
        mock_smart_fitter = Mock()
        mock_smart_fitter.rebalance.return_value = []
        mock_smart_fitter_class.return_value = mock_smart_fitter
        
        # Create planner
        planner = SlidePlanner(mock_parser, enable_ml_layouts=False)
        
        # Create outline with slide that has many bullets
        slide = SlidePlan(
            index=0,
            slide_type="content",
            title="Test Slide",
            bullets=["Bullet 1", "Bullet 2", "Bullet 3", "Bullet 4", "Bullet 5", "Bullet 6"]
        )
        outline = Outline(
            title="Test Presentation",
            slides=[slide]
        )
        
        config = GenerationConfig(max_bullets_per_slide=10)  # High limit
        
        # Plan slides
        planned = planner._plan_individual_slide(slide, config)
        
        # With minimalist template (optimal=3), should mark for splitting at 4.5 bullets
        # 6 bullets > 4.5, so should be marked for splitting
        assert planned.needs_splitting == True
    
    @patch('open_lilli.slide_planner.TemplateIntelligenceEngine')
    @patch('open_lilli.slide_planner.ContentFitAnalyzer')
    @patch('open_lilli.slide_planner.SmartContentFitter')
    def test_technical_template_layout_priorities(
        self,
        mock_smart_fitter_class,
        mock_analyzer_class,
        mock_intelligence_class
    ):
        """Test that technical templates prefer dense layouts."""
        # Setup mocks
        mock_parser = Mock()
        mock_parser.layout_map = {
            "title": 0,
            "content": 1,
            "content_dense": 2,
            "two_column": 3,
            "three_column": 4
        }
        mock_parser.template_path = "template.pptx"
        
        mock_analyzer = Mock()
        mock_analyzer.config = ContentFitConfig()
        mock_analyzer_class.return_value = mock_analyzer
        
        mock_intelligence = Mock()
        mock_intelligence_class.return_value = mock_intelligence
        
        mock_analysis = DesignPatternAnalysis(
            primary_pattern=DesignPattern.TECHNICAL,
            confidence=0.85,
            characteristics={"content_hints": {"optimal_bullet_count": 8}}
        )
        mock_intelligence.analyze_template.return_value = mock_analysis
        
        # Create planner
        planner = SlidePlanner(mock_parser)
        
        # Verify technical template prefers dense layouts
        assert planner.layout_priorities["content"][0] == "content_dense"
        assert "three_column" in planner.layout_priorities["content"]
        assert planner.layout_priorities["chart"][0] == "chart"
    
    @patch('open_lilli.slide_planner.TemplateIntelligenceEngine')
    @patch('open_lilli.slide_planner.ContentFitAnalyzer')
    @patch('open_lilli.slide_planner.SmartContentFitter')
    def test_template_analysis_failure_uses_defaults(
        self,
        mock_smart_fitter_class,
        mock_analyzer_class,
        mock_intelligence_class
    ):
        """Test that template analysis failure falls back to defaults."""
        # Setup mocks
        mock_parser = Mock()
        mock_parser.layout_map = {"title": 0, "content": 1}
        mock_parser.template_path = "template.pptx"
        
        mock_analyzer = Mock()
        mock_analyzer.config = ContentFitConfig()
        mock_analyzer_class.return_value = mock_analyzer
        
        mock_intelligence = Mock()
        mock_intelligence_class.return_value = mock_intelligence
        
        # Make analysis fail
        mock_intelligence.analyze_template.side_effect = Exception("Analysis failed")
        
        # Create planner
        planner = SlidePlanner(mock_parser)
        
        # Should use default pattern and hints
        assert planner.design_pattern == DesignPattern.CLASSIC
        assert planner.content_hints["optimal_bullet_count"] == 5
        assert planner.content_hints["optimal_word_count"] == 50
    
    @patch('open_lilli.slide_planner.TemplateIntelligenceEngine')
    @patch('open_lilli.slide_planner.ContentFitAnalyzer')
    @patch('open_lilli.slide_planner.SmartContentFitter')
    def test_corporate_template_balanced_settings(
        self,
        mock_smart_fitter_class,
        mock_analyzer_class,
        mock_intelligence_class
    ):
        """Test that corporate templates use balanced settings."""
        # Setup mocks
        mock_parser = Mock()
        mock_parser.layout_map = {"title": 0, "content": 1}
        mock_parser.template_path = "template.pptx"
        
        mock_analyzer = Mock()
        mock_config = ContentFitConfig()
        mock_analyzer.config = mock_config
        mock_analyzer_class.return_value = mock_analyzer
        
        mock_intelligence = Mock()
        mock_intelligence_class.return_value = mock_intelligence
        
        mock_analysis = DesignPatternAnalysis(
            primary_pattern=DesignPattern.CORPORATE,
            confidence=0.9,
            characteristics={"content_hints": {"optimal_bullet_count": 5}}
        )
        mock_intelligence.analyze_template.return_value = mock_analysis
        
        # Create planner
        planner = SlidePlanner(mock_parser)
        
        # Verify corporate uses balanced settings
        assert mock_config.lines_per_placeholder == 8  # Standard
        assert mock_config.split_threshold == 1.5  # Standard
        assert mock_config.font_tune_threshold == 1.1  # Standard
    
    @patch('open_lilli.slide_planner.TemplateIntelligenceEngine')
    @patch('open_lilli.slide_planner.ContentFitAnalyzer')
    @patch('open_lilli.slide_planner.SmartContentFitter')
    def test_elegant_template_spacing_preferences(
        self,
        mock_smart_fitter_class,
        mock_analyzer_class,
        mock_intelligence_class
    ):
        """Test that elegant templates prefer generous spacing."""
        # Setup mocks
        mock_parser = Mock()
        mock_parser.layout_map = {"title": 0, "content": 1}
        mock_parser.template_path = "template.pptx"
        
        mock_analyzer = Mock()
        mock_config = ContentFitConfig()
        mock_analyzer.config = mock_config
        mock_analyzer_class.return_value = mock_analyzer
        
        mock_intelligence = Mock()
        mock_intelligence_class.return_value = mock_intelligence
        
        mock_analysis = DesignPatternAnalysis(
            primary_pattern=DesignPattern.ELEGANT,
            confidence=0.85,
            characteristics={"content_hints": {"optimal_bullet_count": 4}}
        )
        mock_intelligence.analyze_template.return_value = mock_analysis
        
        # Create planner
        planner = SlidePlanner(mock_parser)
        
        # Verify elegant template settings
        assert mock_config.lines_per_placeholder == 6  # Moderate density
        assert mock_config.split_threshold == 1.3  # Earlier splitting
        assert mock_config.font_tune_threshold == 1.05  # Early font tuning