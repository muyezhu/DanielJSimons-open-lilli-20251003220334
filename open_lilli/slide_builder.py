"""Enhanced slide builder with text overflow detection and auto-split functionality.

This module provides advanced text overflow detection and automatic slide splitting
capabilities to ensure content fits properly within slide boundaries.
"""

import logging
from typing import List, Optional, Tuple, Dict, Any
from dataclasses import dataclass

from .models import (
    SlidePlan,
    BulletItem,
    ContentFitConfig,
    TemplateStyle,
    GenerationConfig
)
from .content_fit_analyzer import ContentFitAnalyzer
from .template_parser import TemplateParser

logger = logging.getLogger(__name__)


@dataclass
class OverflowAnalysis:
    """Analysis results for text overflow detection."""
    
    slide_index: int
    total_bullets: int
    estimated_lines: int
    available_lines: int
    characters_per_line: int
    total_characters: int
    overflow_ratio: float
    requires_split: bool
    recommended_splits: int
    split_strategy: str  # 'even_split', 'two_column', 'hierarchical'


class SlideBuilder:
    """Enhanced slide builder with intelligent text overflow detection and auto-split."""
    
    def __init__(
        self,
        template_parser: Optional[TemplateParser] = None,
        content_fit_config: Optional[ContentFitConfig] = None,
        max_lines_per_slide: int = 15,
        max_bullets_per_slide: int = 7,
        characters_per_line: int = 60,
        enable_smart_split: bool = True
    ):
        """
        Initialize the SlideBuilder.
        
        Args:
            template_parser: Optional template parser for layout information
            content_fit_config: Configuration for content fit analysis
            max_lines_per_slide: Maximum lines allowed per slide placeholder
            max_bullets_per_slide: Maximum bullet points per slide
            characters_per_line: Average characters per line for estimation
            enable_smart_split: Enable intelligent splitting strategies
        """
        self.template_parser = template_parser
        self.content_fit_config = content_fit_config or ContentFitConfig()
        self.max_lines_per_slide = max_lines_per_slide
        self.max_bullets_per_slide = max_bullets_per_slide
        self.characters_per_line = characters_per_line
        self.enable_smart_split = enable_smart_split
        
        # Initialize content fit analyzer for advanced analysis
        self.content_analyzer = ContentFitAnalyzer(content_fit_config)
        
        logger.info(f"SlideBuilder initialized with max_lines={max_lines_per_slide}, "
                   f"max_bullets={max_bullets_per_slide}, chars_per_line={characters_per_line}")
    
    def analyze_overflow(self, slide: SlidePlan) -> OverflowAnalysis:
        """
        Analyze a slide for text overflow.
        
        Args:
            slide: SlidePlan to analyze
            
        Returns:
            OverflowAnalysis with detailed overflow information
        """
        # Get bullet texts (supports hierarchical bullets)
        bullet_texts = slide.get_bullet_texts()
        total_bullets = len(bullet_texts)
        
        # Estimate lines needed
        title_lines = self._estimate_lines_for_text(slide.title)
        bullet_lines = 0
        total_characters = len(slide.title)
        
        for bullet in bullet_texts:
            lines = self._estimate_lines_for_text(bullet)
            bullet_lines += lines
            total_characters += len(bullet)
        
        # Total lines = title + bullets + spacing between bullets
        estimated_lines = title_lines + bullet_lines + total_bullets
        
        # Adjust available lines based on slide content
        available_lines = self.max_lines_per_slide
        if slide.image_query or slide.chart_data:
            # Visual content reduces available text space
            available_lines = int(available_lines * 0.6)
        
        # Calculate overflow ratio
        overflow_ratio = estimated_lines / max(available_lines, 1)
        
        # Determine if split is required
        # Only require split if we have significant overflow AND can actually split
        requires_split = (
            (overflow_ratio > 1.2 or total_bullets > self.max_bullets_per_slide) and
            total_bullets > 1  # Can only split if we have multiple bullets
        )
        
        # Calculate recommended number of splits
        recommended_splits = 1
        if requires_split:
            # Consider both overflow ratio and bullet count
            if overflow_ratio > 2.0:
                recommended_splits = 3
            elif overflow_ratio > 1.5 or total_bullets > self.max_bullets_per_slide * 2:
                recommended_splits = 2
            
            # Also consider if we need more splits due to bullet count alone
            min_splits_for_bullets = (total_bullets + self.max_bullets_per_slide - 1) // self.max_bullets_per_slide
            recommended_splits = max(recommended_splits, min_splits_for_bullets)
        
        # Determine split strategy
        split_strategy = self._determine_split_strategy(
            slide, total_bullets, overflow_ratio
        )
        
        logger.debug(f"Slide {slide.index}: {estimated_lines} lines estimated, "
                    f"{available_lines} available, ratio={overflow_ratio:.2f}, "
                    f"split={requires_split}, strategy={split_strategy}")
        
        return OverflowAnalysis(
            slide_index=slide.index,
            total_bullets=total_bullets,
            estimated_lines=estimated_lines,
            available_lines=available_lines,
            characters_per_line=self.characters_per_line,
            total_characters=total_characters,
            overflow_ratio=overflow_ratio,
            requires_split=requires_split,
            recommended_splits=recommended_splits,
            split_strategy=split_strategy
        )
    
    def build_slides_with_overflow_detection(
        self,
        slides: List[SlidePlan],
        auto_split: bool = True,
        preserve_hierarchy: bool = True
    ) -> List[SlidePlan]:
        """
        Build slides with automatic overflow detection and splitting.
        
        Args:
            slides: List of slide plans to process
            auto_split: Automatically split overflowing slides
            preserve_hierarchy: Preserve bullet hierarchy when splitting
            
        Returns:
            List of processed slides with overflow issues resolved
        """
        processed_slides = []
        
        for slide in slides:
            # Analyze overflow for this slide
            overflow_analysis = self.analyze_overflow(slide)
            
            if overflow_analysis.requires_split and auto_split:
                # Split the slide based on the recommended strategy
                split_slides = self._split_slide_with_strategy(
                    slide,
                    overflow_analysis,
                    preserve_hierarchy
                )
                
                # Check if split slides still have overflow (for very long text)
                final_split_slides = []
                for split_slide in split_slides:
                    split_analysis = self.analyze_overflow(split_slide)
                    if split_analysis.requires_split and len(split_slide.bullets) > 1:
                        # Need to split further
                        further_splits = self._split_slide_with_strategy(
                            split_slide,
                            split_analysis,
                            preserve_hierarchy
                        )
                        final_split_slides.extend(further_splits)
                    else:
                        final_split_slides.append(split_slide)
                
                processed_slides.extend(final_split_slides)
                
                logger.info(f"Slide {slide.index}: Split into {len(final_split_slides)} slides "
                           f"due to overflow (ratio={overflow_analysis.overflow_ratio:.2f}, "
                           f"bullets={overflow_analysis.total_bullets})")
            else:
                # No split needed or auto_split disabled
                processed_slides.append(slide)
                
                if overflow_analysis.requires_split:
                    logger.warning(f"Slide {slide.index}: Overflow detected but auto_split disabled "
                                 f"(ratio={overflow_analysis.overflow_ratio:.2f})")
        
        # Re-index slides after processing
        for i, slide in enumerate(processed_slides):
            slide.index = i
        
        logger.info(f"Processed {len(slides)} slides into {len(processed_slides)} slides")
        
        return processed_slides
    
    def _estimate_lines_for_text(self, text: str) -> int:
        """
        Estimate the number of lines needed for a text string.
        
        Args:
            text: Text to estimate lines for
            
        Returns:
            Estimated number of lines
        """
        if not text:
            return 0
        
        # Account for word wrapping
        words = text.split()
        current_line_length = 0
        lines = 1
        
        for word in words:
            word_length = len(word) + 1  # +1 for space
            if current_line_length + word_length > self.characters_per_line:
                lines += 1
                current_line_length = word_length
            else:
                current_line_length += word_length
        
        return lines
    
    def _determine_split_strategy(
        self,
        slide: SlidePlan,
        total_bullets: int,
        overflow_ratio: float
    ) -> str:
        """
        Determine the best strategy for splitting a slide.
        
        Args:
            slide: Slide to analyze
            total_bullets: Total number of bullets
            overflow_ratio: Calculated overflow ratio
            
        Returns:
            Split strategy name
        """
        if not self.enable_smart_split:
            return 'even_split'
        
        # If hierarchical bullets exist, prefer hierarchical splitting
        if slide.bullet_hierarchy is not None:
            return 'hierarchical'
        
        # For mild overflow with reasonable bullet count, try two-column layout first
        if overflow_ratio < 1.5 and total_bullets <= 10:
            if self.template_parser and self._has_two_column_layout():
                return 'two_column'
        
        # Default to even splitting
        return 'even_split'
    
    def _has_two_column_layout(self) -> bool:
        """Check if template has a two-column layout available."""
        if not self.template_parser:
            return False
        
        try:
            layout_id = self.template_parser.get_layout_index('two_column')
            return layout_id is not None
        except:
            return False
    
    def _split_slide_with_strategy(
        self,
        slide: SlidePlan,
        overflow_analysis: OverflowAnalysis,
        preserve_hierarchy: bool
    ) -> List[SlidePlan]:
        """
        Split a slide using the recommended strategy.
        
        Args:
            slide: Slide to split
            overflow_analysis: Overflow analysis results
            preserve_hierarchy: Whether to preserve bullet hierarchy
            
        Returns:
            List of split slides
        """
        strategy = overflow_analysis.split_strategy
        
        if strategy == 'two_column':
            # Try to switch to two-column layout first
            result = self._try_two_column_conversion(slide)
            if result:
                return [result]
            # Fall back to even split if two-column doesn't work
            strategy = 'even_split'
        
        if strategy == 'hierarchical' and preserve_hierarchy:
            return self._split_hierarchical(
                slide,
                overflow_analysis.recommended_splits
            )
        
        # Default even split
        return self._split_even(
            slide,
            overflow_analysis.recommended_splits
        )
    
    def _try_two_column_conversion(self, slide: SlidePlan) -> Optional[SlidePlan]:
        """
        Try to convert slide to two-column layout.
        
        Args:
            slide: Slide to convert
            
        Returns:
            Converted slide or None if not possible
        """
        if not self.template_parser:
            return None
        
        try:
            two_column_id = self.template_parser.get_layout_index('two_column')
            if two_column_id is not None:
                converted = slide.model_copy()
                converted.layout_id = two_column_id
                
                # Re-analyze to confirm it fits
                new_analysis = self.analyze_overflow(converted)
                if not new_analysis.requires_split:
                    logger.info(f"Slide {slide.index}: Converted to two-column layout to resolve overflow")
                    return converted
        except Exception as e:
            logger.debug(f"Failed to convert to two-column: {e}")
        
        return None
    
    def _split_even(
        self,
        slide: SlidePlan,
        num_splits: int
    ) -> List[SlidePlan]:
        """
        Split slide evenly into multiple slides.
        
        Args:
            slide: Slide to split
            num_splits: Number of slides to create
            
        Returns:
            List of split slides
        """
        bullet_texts = slide.get_bullet_texts()
        if not bullet_texts:
            return [slide]
        
        # Calculate bullets per slide, ensuring we don't exceed max_bullets_per_slide
        total_bullets = len(bullet_texts)
        bullets_per_slide = min(
            self.max_bullets_per_slide,
            max(1, total_bullets // num_splits)
        )
        
        # Recalculate num_splits if needed to ensure no slide exceeds max
        actual_splits_needed = (total_bullets + self.max_bullets_per_slide - 1) // self.max_bullets_per_slide
        num_splits = max(num_splits, actual_splits_needed)
        
        split_slides = []
        current_idx = 0
        
        while current_idx < total_bullets:
            # Calculate end index for this slide
            end_idx = min(current_idx + self.max_bullets_per_slide, total_bullets)
            
            split_slide = slide.model_copy()
            
            # Handle both legacy and hierarchical bullets
            if slide.bullet_hierarchy is not None:
                # For hierarchical, we need to maintain structure
                split_slide.bullet_hierarchy = slide.bullet_hierarchy[current_idx:end_idx]
                split_slide.bullets = []
            else:
                split_slide.bullets = slide.bullets[current_idx:end_idx]
                split_slide.bullet_hierarchy = None
            
            # Update title to indicate part
            part_num = len(split_slides) + 1
            split_slide.title = f"{slide.title} (Part {part_num})"
            
            # Update speaker notes
            if end_idx < total_bullets:
                split_slide.speaker_notes = f"Part {part_num} - continue to next slide"
            else:
                split_slide.speaker_notes = f"Final part {part_num}"
            
            split_slides.append(split_slide)
            current_idx = end_idx
        
        # Update titles with total count
        total_parts = len(split_slides)
        for i, split_slide in enumerate(split_slides):
            if total_parts > 1:
                split_slide.title = f"{slide.title} (Part {i + 1}/{total_parts})"
                if i < total_parts - 1:
                    split_slide.speaker_notes = f"Part {i + 1} of {total_parts} - continue to next slide"
                else:
                    split_slide.speaker_notes = f"Final part ({i + 1} of {total_parts})"
        
        return split_slides
    
    def _split_hierarchical(
        self,
        slide: SlidePlan,
        num_splits: int
    ) -> List[SlidePlan]:
        """
        Split slide while preserving hierarchical bullet structure.
        
        Args:
            slide: Slide to split
            num_splits: Number of slides to create
            
        Returns:
            List of split slides preserving hierarchy
        """
        if slide.bullet_hierarchy is None:
            # Fall back to even split if no hierarchy
            return self._split_even(slide, num_splits)
        
        # Use content analyzer's hierarchical splitting
        split_slides = []
        bullets_per_slide = max(1, len(slide.bullet_hierarchy) // num_splits)
        
        chunks = self.content_analyzer._chunk_hierarchical_bullets(
            slide.bullet_hierarchy,
            bullets_per_slide
        )
        
        for i, chunk in enumerate(chunks):
            split_slide = slide.model_copy()
            split_slide.bullet_hierarchy = chunk
            split_slide.bullets = []  # Clear legacy bullets
            
            # Update title and notes
            if len(chunks) > 1:
                split_slide.title = f"{slide.title} (Part {i + 1}/{len(chunks)})"
                
                if i < len(chunks) - 1:
                    split_slide.speaker_notes = f"Part {i + 1} of {len(chunks)} - continue to next slide"
                else:
                    split_slide.speaker_notes = f"Final part ({i + 1} of {len(chunks)})"
            
            split_slides.append(split_slide)
        
        return split_slides
    
    def get_overflow_summary(
        self,
        slides: List[SlidePlan]
    ) -> Dict[str, Any]:
        """
        Get a summary of overflow analysis for multiple slides.
        
        Args:
            slides: List of slides to analyze
            
        Returns:
            Summary dictionary with statistics
        """
        analyses = [self.analyze_overflow(slide) for slide in slides]
        
        total_slides = len(slides)
        overflowing_slides = sum(1 for a in analyses if a.requires_split)
        total_recommended_splits = sum(a.recommended_splits for a in analyses if a.requires_split)
        
        strategies = {}
        for analysis in analyses:
            if analysis.requires_split:
                strategy = analysis.split_strategy
                strategies[strategy] = strategies.get(strategy, 0) + 1
        
        avg_overflow_ratio = sum(a.overflow_ratio for a in analyses) / total_slides if total_slides > 0 else 0
        max_overflow_ratio = max((a.overflow_ratio for a in analyses), default=0)
        
        return {
            'total_slides': total_slides,
            'overflowing_slides': overflowing_slides,
            'overflow_percentage': (overflowing_slides / total_slides * 100) if total_slides > 0 else 0,
            'total_recommended_splits': total_recommended_splits,
            'expected_final_slides': total_slides - overflowing_slides + total_recommended_splits,
            'split_strategies': strategies,
            'avg_overflow_ratio': avg_overflow_ratio,
            'max_overflow_ratio': max_overflow_ratio,
            'details': [
                {
                    'slide_index': a.slide_index,
                    'overflow_ratio': a.overflow_ratio,
                    'requires_split': a.requires_split,
                    'recommended_splits': a.recommended_splits,
                    'strategy': a.split_strategy
                }
                for a in analyses if a.requires_split
            ]
        }