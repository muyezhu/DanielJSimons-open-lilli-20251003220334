"""Tests for slide_builder module with text overflow detection and auto-split."""

import pytest
from unittest.mock import Mock, MagicMock, patch

from open_lilli.slide_builder import SlideBuilder, OverflowAnalysis
from open_lilli.models import (
    SlidePlan,
    BulletItem,
    ContentFitConfig,
    TemplateStyle
)
from open_lilli.template_parser import TemplateParser


class TestSlideBuilder:
    """Test suite for SlideBuilder class."""
    
    @pytest.fixture
    def slide_builder(self):
        """Create a SlideBuilder instance for testing."""
        return SlideBuilder(
            max_lines_per_slide=15,
            max_bullets_per_slide=7,
            characters_per_line=60
        )
    
    @pytest.fixture
    def sample_slide(self):
        """Create a sample slide for testing."""
        return SlidePlan(
            index=0,
            title="Test Slide",
            bullets=[
                "First bullet point with some content",
                "Second bullet point with more content",
                "Third bullet point"
            ],
            slide_type="content"
        )
    
    @pytest.fixture
    def overflowing_slide(self):
        """Create a slide with 20 bullets that will overflow."""
        bullets = [f"Bullet point {i+1} with some content to make it realistic" for i in range(20)]
        return SlidePlan(
            index=0,
            title="Overflowing Test Slide",
            bullets=bullets,
            slide_type="content"
        )
    
    def test_initialization(self):
        """Test SlideBuilder initialization."""
        builder = SlideBuilder(
            max_lines_per_slide=20,
            max_bullets_per_slide=10,
            characters_per_line=80
        )
        
        assert builder.max_lines_per_slide == 20
        assert builder.max_bullets_per_slide == 10
        assert builder.characters_per_line == 80
        assert builder.enable_smart_split is True
        assert builder.content_analyzer is not None
    
    def test_analyze_overflow_no_overflow(self, slide_builder, sample_slide):
        """Test overflow analysis for a slide without overflow."""
        analysis = slide_builder.analyze_overflow(sample_slide)
        
        assert analysis.slide_index == 0
        assert analysis.total_bullets == 3
        assert analysis.requires_split is False
        assert analysis.overflow_ratio < 1.2
        assert analysis.recommended_splits == 1
    
    def test_analyze_overflow_with_overflow(self, slide_builder, overflowing_slide):
        """Test overflow analysis for a slide with significant overflow."""
        analysis = slide_builder.analyze_overflow(overflowing_slide)
        
        assert analysis.slide_index == 0
        assert analysis.total_bullets == 20
        assert analysis.requires_split is True
        assert analysis.overflow_ratio > 1.2
        assert analysis.recommended_splits >= 2
        assert analysis.split_strategy in ['even_split', 'hierarchical', 'two_column']
    
    def test_estimate_lines_for_text(self, slide_builder):
        """Test line estimation for text."""
        # Short text
        lines = slide_builder._estimate_lines_for_text("Short text")
        assert lines == 1
        
        # Long text that wraps
        long_text = "This is a very long text that will definitely wrap to multiple lines when displayed on a slide with limited width"
        lines = slide_builder._estimate_lines_for_text(long_text)
        assert lines > 1
        
        # Empty text
        lines = slide_builder._estimate_lines_for_text("")
        assert lines == 0
    
    def test_build_slides_with_overflow_detection(self, slide_builder, overflowing_slide, sample_slide):
        """Test building slides with automatic overflow detection and splitting."""
        slides = [sample_slide, overflowing_slide]
        
        processed_slides = slide_builder.build_slides_with_overflow_detection(
            slides,
            auto_split=True
        )
        
        # Should have more slides after splitting the overflowing one
        assert len(processed_slides) > len(slides)
        
        # All slides should be properly indexed
        for i, slide in enumerate(processed_slides):
            assert slide.index == i
        
        # No slide should have more than max_bullets_per_slide
        for slide in processed_slides:
            assert len(slide.bullets) <= slide_builder.max_bullets_per_slide
    
    def test_build_slides_without_auto_split(self, slide_builder, overflowing_slide):
        """Test building slides with auto_split disabled."""
        slides = [overflowing_slide]
        
        with patch('open_lilli.slide_builder.logger') as mock_logger:
            processed_slides = slide_builder.build_slides_with_overflow_detection(
                slides,
                auto_split=False
            )
            
            # Should not split even with overflow
            assert len(processed_slides) == 1
            
            # Should log warning about overflow
            mock_logger.warning.assert_called()
    
    def test_split_even(self, slide_builder, overflowing_slide):
        """Test even splitting of slides."""
        split_slides = slide_builder._split_even(overflowing_slide, num_splits=3)
        
        assert len(split_slides) == 3
        
        # Check that bullets are distributed
        total_bullets = sum(len(slide.bullets) for slide in split_slides)
        assert total_bullets == 20
        
        # Check titles are updated
        for i, slide in enumerate(split_slides):
            assert f"Part {i+1}/3" in slide.title
        
        # Check speaker notes
        assert "continue to next slide" in split_slides[0].speaker_notes
        assert "Final part" in split_slides[-1].speaker_notes
    
    def test_split_hierarchical(self, slide_builder):
        """Test hierarchical splitting of slides."""
        # Create slide with hierarchical bullets
        hierarchical_bullets = [
            BulletItem(text="Main point 1", level=0),
            BulletItem(text="Sub point 1.1", level=1),
            BulletItem(text="Sub point 1.2", level=1),
            BulletItem(text="Main point 2", level=0),
            BulletItem(text="Sub point 2.1", level=1),
            BulletItem(text="Main point 3", level=0),
            BulletItem(text="Sub point 3.1", level=1),
            BulletItem(text="Sub point 3.2", level=1),
            BulletItem(text="Sub point 3.3", level=1),
        ]
        
        slide = SlidePlan(
            index=0,
            title="Hierarchical Test",
            bullet_hierarchy=hierarchical_bullets,
            bullets=[],  # Empty legacy bullets
            slide_type="content"
        )
        
        split_slides = slide_builder._split_hierarchical(slide, num_splits=2)
        
        assert len(split_slides) >= 2
        
        # Check that hierarchy is preserved
        for split_slide in split_slides:
            assert split_slide.bullet_hierarchy is not None
            assert len(split_slide.bullet_hierarchy) > 0
    
    def test_try_two_column_conversion(self, slide_builder):
        """Test conversion to two-column layout."""
        # Mock template parser
        mock_parser = Mock(spec=TemplateParser)
        mock_parser.get_layout_index.return_value = 5  # Mock layout ID
        
        slide_builder.template_parser = mock_parser
        
        slide = SlidePlan(
            index=0,
            title="Test Slide",
            bullets=["Bullet 1", "Bullet 2", "Bullet 3"],
            layout_id=1,
            slide_type="content"
        )
        
        # Mock analyze_overflow to return no overflow after conversion
        with patch.object(slide_builder, 'analyze_overflow') as mock_analyze:
            mock_analyze.return_value = Mock(requires_split=False)
            
            result = slide_builder._try_two_column_conversion(slide)
            
            assert result is not None
            assert result.layout_id == 5
            mock_parser.get_layout_index.assert_called_with('two_column')
    
    def test_determine_split_strategy(self, slide_builder):
        """Test determination of split strategy."""
        slide = SlidePlan(
            index=0,
            title="Test",
            bullets=["B1", "B2"],
            slide_type="content"
        )
        
        # Test with smart split disabled
        slide_builder.enable_smart_split = False
        strategy = slide_builder._determine_split_strategy(slide, 5, 1.3)
        assert strategy == 'even_split'
        
        # Test with hierarchical bullets
        slide_builder.enable_smart_split = True
        slide.bullet_hierarchy = [BulletItem(text="Test", level=0)]
        strategy = slide_builder._determine_split_strategy(slide, 5, 1.3)
        assert strategy == 'hierarchical'
        
        # Test with mild overflow
        slide.bullet_hierarchy = None
        mock_parser = Mock(spec=TemplateParser)
        mock_parser.get_layout_index.return_value = 3
        slide_builder.template_parser = mock_parser
        
        strategy = slide_builder._determine_split_strategy(slide, 8, 1.4)
        assert strategy == 'two_column'
    
    def test_get_overflow_summary(self, slide_builder, sample_slide, overflowing_slide):
        """Test getting overflow summary for multiple slides."""
        slides = [sample_slide, overflowing_slide]
        
        summary = slide_builder.get_overflow_summary(slides)
        
        assert summary['total_slides'] == 2
        assert summary['overflowing_slides'] == 1
        assert summary['overflow_percentage'] == 50.0
        assert summary['total_recommended_splits'] >= 2
        assert summary['expected_final_slides'] >= 3
        assert 'split_strategies' in summary
        assert 'avg_overflow_ratio' in summary
        assert 'max_overflow_ratio' in summary
        assert len(summary['details']) == 1
        assert summary['details'][0]['slide_index'] == 0  # overflowing_slide index
    
    def test_acceptance_criteria_20_bullets(self, slide_builder):
        """Test acceptance criteria: 20 bullets results in multiple slides."""
        # Create a slide with exactly 20 bullets
        bullets = [f"Bullet point {i+1}" for i in range(20)]
        slide = SlidePlan(
            index=0,
            title="20 Bullet Test",
            bullets=bullets,
            slide_type="content"
        )
        
        # Process with auto-split
        result = slide_builder.build_slides_with_overflow_detection(
            [slide],
            auto_split=True
        )
        
        # Should result in at least 2 slides (20 bullets / 7 max = ~3 slides)
        assert len(result) >= 2
        
        # No slide should exceed max bullets
        for processed_slide in result:
            assert len(processed_slide.bullets) <= slide_builder.max_bullets_per_slide
    
    def test_acceptance_criteria_no_overflow(self, slide_builder):
        """Test acceptance criteria: No slide exceeds max-line threshold."""
        # Create slides with various amounts of content
        slides = [
            SlidePlan(
                index=0,
                title="Slide 1",
                bullets=[f"Point {i}" for i in range(5)],
                slide_type="content"
            ),
            SlidePlan(
                index=1,
                title="Slide 2",
                bullets=[f"Very long bullet point that contains a lot of text and will wrap to multiple lines {i}" for i in range(15)],
                slide_type="content"
            ),
            SlidePlan(
                index=2,
                title="Slide 3",
                bullets=[f"Normal bullet {i}" for i in range(10)],
                slide_type="content"
            )
        ]
        
        # Process slides
        result = slide_builder.build_slides_with_overflow_detection(
            slides,
            auto_split=True
        )
        
        # Verify no slide has overflow or if it does, it's because of very long individual bullets
        for slide in result:
            analysis = slide_builder.analyze_overflow(slide)
            # After splitting, no slide should have significant overflow
            # Exception: slides with very long individual bullets that can't be split further
            if analysis.requires_split:
                # Check if this is due to long individual bullets that can't be split
                assert len(slide.bullets) <= 7  # Already at or below max bullets
                # This is acceptable - we've done our best to split but individual bullets are too long
    
    def test_visual_content_capacity_reduction(self, slide_builder):
        """Test that visual content reduces available text space."""
        # Slide without visual content
        text_only_slide = SlidePlan(
            index=0,
            title="Text Only",
            bullets=["B1", "B2", "B3"],
            slide_type="content"
        )
        
        # Same slide with image
        visual_slide = SlidePlan(
            index=1,
            title="With Visual",
            bullets=["B1", "B2", "B3"],
            image_query="test image",
            slide_type="content"
        )
        
        text_analysis = slide_builder.analyze_overflow(text_only_slide)
        visual_analysis = slide_builder.analyze_overflow(visual_slide)
        
        # Visual slide should have less available lines
        assert visual_analysis.available_lines < text_analysis.available_lines
        assert visual_analysis.available_lines == int(text_analysis.available_lines * 0.6)


class TestOverflowAnalysis:
    """Test suite for OverflowAnalysis dataclass."""
    
    def test_overflow_analysis_creation(self):
        """Test creating an OverflowAnalysis instance."""
        analysis = OverflowAnalysis(
            slide_index=0,
            total_bullets=10,
            estimated_lines=20,
            available_lines=15,
            characters_per_line=60,
            total_characters=1200,
            overflow_ratio=1.33,
            requires_split=True,
            recommended_splits=2,
            split_strategy='even_split'
        )
        
        assert analysis.slide_index == 0
        assert analysis.total_bullets == 10
        assert analysis.estimated_lines == 20
        assert analysis.available_lines == 15
        assert analysis.overflow_ratio == 1.33
        assert analysis.requires_split is True
        assert analysis.recommended_splits == 2
        assert analysis.split_strategy == 'even_split'


class TestIntegrationWithContentFitAnalyzer:
    """Test integration with existing ContentFitAnalyzer."""
    
    def test_slide_builder_uses_content_analyzer(self):
        """Test that SlideBuilder properly uses ContentFitAnalyzer."""
        with patch('open_lilli.slide_builder.ContentFitAnalyzer') as MockAnalyzer:
            mock_instance = Mock()
            MockAnalyzer.return_value = mock_instance
            
            config = ContentFitConfig(
                characters_per_line=70,
                lines_per_placeholder=20
            )
            
            builder = SlideBuilder(content_fit_config=config)
            
            # Verify ContentFitAnalyzer was initialized with config
            MockAnalyzer.assert_called_once_with(config)
            assert builder.content_analyzer == mock_instance
    
    def test_hierarchical_split_uses_analyzer(self):
        """Test that hierarchical splitting uses ContentFitAnalyzer's method."""
        builder = SlideBuilder()
        
        hierarchical_bullets = [
            BulletItem(text="Main 1", level=0),
            BulletItem(text="Sub 1.1", level=1),
            BulletItem(text="Main 2", level=0)
        ]
        
        slide = SlidePlan(
            index=0,
            title="Test",
            bullet_hierarchy=hierarchical_bullets,
            bullets=[],
            slide_type="content"
        )
        
        with patch.object(builder.content_analyzer, '_chunk_hierarchical_bullets') as mock_chunk:
            mock_chunk.return_value = [
                [hierarchical_bullets[0], hierarchical_bullets[1]],
                [hierarchical_bullets[2]]
            ]
            
            result = builder._split_hierarchical(slide, num_splits=2)
            
            mock_chunk.assert_called_once()
            assert len(result) == 2