"""
Template Intelligence Engine to analyze and classify template design patterns.
"""

import logging
from typing import Dict, Any, List

from .models import DesignPattern, TemplateStyle
from .template_parser import TemplateParser

logger = logging.getLogger(__name__)


class TemplateIntelligenceEngine:
    """
    Analyzes a template's visual characteristics to determine its design pattern,
    such as 'minimalist' or 'corporate'.
    """

    def __init__(self, template_parser: TemplateParser):
        """
        Initialize the engine.

        Args:
            template_parser: An instance of TemplateParser for the template to be analyzed.
        """
        self.parser = template_parser
        self.template_style = self.parser.get_template_style()

    def analyze_template(self) -> DesignPattern:
        """
        Analyzes the template and returns a DesignPattern object.

        Returns:
            A DesignPattern object classifying the template's style.
        """
        logger.info(f"Starting design pattern analysis for {self.parser.template_path}")

        # Heuristic scores
        density_score = self._calculate_density_score()
        complexity_score = self._calculate_complexity_score()
        formalness_score = self._calculate_formalness_score()

        # Classify based on scores
        style_name = self._classify_style(density_score, complexity_score, formalness_score)

        design_pattern = DesignPattern(
            style_name=style_name,
            density_score=density_score,
            complexity_score=complexity_score,
            formalness_score=formalness_score,
            dominant_colors=self._get_dominant_colors(),
            key_fonts=self._get_key_fonts()
        )

        logger.info(f"Design pattern analysis complete. Classified as: '{style_name}'")
        return design_pattern

    def _calculate_density_score(self) -> float:
        """
        Calculate a score for content density based on placeholder count and size.
        Score is from 0.0 (sparse) to 1.0 (dense).
        """
        total_placeholders = 0
        layout_count = 0
        for layout in self.parser.prs.slide_layouts:
            # We only consider layouts that seem to be for content
            if "content" in layout.name.lower() or "column" in layout.name.lower():
                total_placeholders += len(layout.placeholders)
                layout_count += 1
        
        if layout_count == 0:
            return 0.5  # Default if no content layouts found

        avg_placeholders = total_placeholders / layout_count
        
        # Normalize score (e.g., 2 placeholders is sparse, 5+ is dense)
        density_score = min(1.0, (avg_placeholders - 2) / 3.0)
        return max(0.0, density_score)

    def _calculate_complexity_score(self) -> float:
        """
        Calculate a score for visual complexity based on color and font variety.
        Score is from 0.0 (simple) to 1.0 (complex).
        """
        # Color complexity
        num_colors = len(self.parser.palette)
        color_complexity = max(0.0, min(1.0, (num_colors - 2) / 6.0)) # 2 colors is simple, 8+ is complex

        # Font complexity
        font_names = set()
        if self.template_style.master_font:
            font_names.add(self.template_style.master_font.name)
        for style in self.template_style.placeholder_styles.values():
            if style.default_font:
                font_names.add(style.default_font.name)
        
        font_complexity = max(0.0, min(1.0, (len(font_names) - 1) / 3.0)) # 1 font is simple, 4+ is complex

        # Average the two complexities
        return (color_complexity + font_complexity) / 2.0

    def _calculate_formalness_score(self) -> float:
        """
        Calculate a score for formalness based on font choice and color saturation.
        Score is from 0.0 (informal) to 1.0 (formal).
        """
        # Font formalness (serif fonts are generally more formal)
        serif_fonts = ["Times New Roman", "Georgia", "Garamond"]
        sans_serif_fonts = ["Arial", "Helvetica", "Calibri", "Verdana"]
        
        font_name = self.template_style.theme_fonts.get('major', 'Calibri')
        font_score = 0.5
        if font_name in serif_fonts:
            font_score = 0.8
        elif font_name in sans_serif_fonts:
            font_score = 0.4

        # Color formalness (desaturated colors are more formal)
        # This requires a proper color library to calculate saturation.
        # We'll use a placeholder logic.
        color_score = 0.5 # Default

        return (font_score + color_score) / 2.0

    def _classify_style(self, density: float, complexity: float, formalness: float) -> str:
        """Classify the template style based on heuristic scores."""
        if density < 0.4 and complexity < 0.4:
            return "minimalist"
        if formalness > 0.6 and complexity >= 0.5:
            return "corporate"
        if density > 0.7 and complexity > 0.6:
            return "data_heavy"
        if formalness < 0.4 and complexity < 0.5:
            return "creative"
        
        return "standard"

    def _get_dominant_colors(self) -> List[str]:
        """Extract the main accent colors."""
        return [self.parser.palette.get(c, '') for c in ['acc1', 'acc2', 'acc3'] if self.parser.palette.get(c)]

    def _get_key_fonts(self) -> Dict[str, str]:
        """Extract the main fonts used for headings and body."""
        return self.template_style.theme_fonts