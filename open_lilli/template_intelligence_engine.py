"""Template intelligence engine for analyzing template design patterns."""

import logging
from typing import Dict, List, Optional, Any
from enum import Enum

from pptx import Presentation
from pptx.slide import SlideLayout
from pptx.util import Inches, Pt

from .models import TemplateStyle
from .template_parser import TemplateParser

logger = logging.getLogger(__name__)


class DesignPattern(Enum):
    """Enumeration of template design patterns."""
    
    MINIMALIST = "minimalist"
    CORPORATE = "corporate"
    CREATIVE = "creative"
    ACADEMIC = "academic"
    TECHNICAL = "technical"
    PLAYFUL = "playful"
    ELEGANT = "elegant"
    MODERN = "modern"
    CLASSIC = "classic"
    BOLD = "bold"


class DesignPatternAnalysis:
    """Analysis results for template design pattern."""
    
    def __init__(
        self,
        primary_pattern: DesignPattern,
        confidence: float,
        secondary_patterns: Optional[List[DesignPattern]] = None,
        characteristics: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize design pattern analysis.
        
        Args:
            primary_pattern: Main design pattern detected
            confidence: Confidence score (0.0-1.0)
            secondary_patterns: Other patterns detected
            characteristics: Detailed characteristics found
        """
        self.primary_pattern = primary_pattern
        self.confidence = confidence
        self.secondary_patterns = secondary_patterns or []
        self.characteristics = characteristics or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "primary_pattern": self.primary_pattern.value,
            "confidence": self.confidence,
            "secondary_patterns": [p.value for p in self.secondary_patterns],
            "characteristics": self.characteristics
        }
    
    def __repr__(self) -> str:
        """String representation."""
        secondary = f", secondary: {[p.value for p in self.secondary_patterns]}" if self.secondary_patterns else ""
        return f"DesignPattern({self.primary_pattern.value}, confidence: {self.confidence:.2f}{secondary})"


class TemplateCharacteristics:
    """Detailed characteristics of a template."""
    
    def __init__(self):
        """Initialize template characteristics."""
        # Visual hierarchy
        self.visual_hierarchy = {
            "title_prominence": 0.0,  # 0-1 scale
            "content_density": 0.0,    # 0-1 scale
            "white_space_ratio": 0.0,  # 0-1 scale
            "layout_complexity": 0.0,  # 0-1 scale
        }
        
        # Spacing preferences
        self.spacing_prefs = {
            "margin_size": "normal",    # tight, normal, generous
            "line_spacing": "normal",    # tight, normal, loose
            "bullet_spacing": "normal",  # compact, normal, spacious
            "element_padding": "normal", # minimal, normal, generous
        }
        
        # Color usage
        self.color_usage = {
            "color_count": 0,           # Number of colors in palette
            "vibrancy": "neutral",      # muted, neutral, vibrant
            "contrast_level": "medium", # low, medium, high
            "monochrome": False,        # True if mostly grayscale
        }
        
        # Typography
        self.typography = {
            "font_variety": 1,          # Number of different fonts
            "font_style": "sans-serif", # serif, sans-serif, mixed
            "font_weight_range": "normal", # light, normal, bold, varied
            "decorative_fonts": False,  # True if decorative fonts used
        }
        
        # Layout patterns
        self.layout_patterns = {
            "grid_based": False,        # True if strict grid alignment
            "asymmetric": False,        # True if asymmetric layouts
            "multi_column": False,      # True if multi-column layouts common
            "image_heavy": False,       # True if many image placeholders
        }
        
        # Content optimization hints
        self.content_hints = {
            "optimal_bullet_count": 5,  # Recommended bullets per slide
            "optimal_word_count": 50,   # Recommended words per slide
            "supports_hierarchy": True, # Supports multi-level bullets
            "supports_visuals": True,   # Has good visual support
        }


class TemplateIntelligenceEngine:
    """Analyzes templates to extract design patterns and intelligence."""
    
    def __init__(self):
        """Initialize the intelligence engine."""
        logger.info("TemplateIntelligenceEngine initialized")
    
    def analyze_template(
        self,
        template_path: str
    ) -> DesignPatternAnalysis:
        """
        Analyze a template and extract its design pattern.
        
        Args:
            template_path: Path to the PowerPoint template
            
        Returns:
            DesignPatternAnalysis with detected pattern and characteristics
        """
        logger.info(f"Analyzing template design pattern: {template_path}")
        
        try:
            # Parse the template
            parser = TemplateParser(template_path)
            
            # Extract characteristics
            characteristics = self._extract_characteristics(parser)
            
            # Detect design pattern
            pattern_analysis = self._detect_design_pattern(characteristics, parser)
            
            # Store detailed characteristics in analysis
            pattern_analysis.characteristics = {
                "visual_hierarchy": characteristics.visual_hierarchy,
                "spacing_prefs": characteristics.spacing_prefs,
                "color_usage": characteristics.color_usage,
                "typography": characteristics.typography,
                "layout_patterns": characteristics.layout_patterns,
                "content_hints": characteristics.content_hints,
            }
            
            logger.info(f"Detected pattern: {pattern_analysis.primary_pattern.value} "
                       f"(confidence: {pattern_analysis.confidence:.2f})")
            
            return pattern_analysis
            
        except Exception as e:
            logger.error(f"Failed to analyze template: {e}")
            # Return default pattern on error
            return DesignPatternAnalysis(
                primary_pattern=DesignPattern.CLASSIC,
                confidence=0.5,
                characteristics={}
            )
    
    def _extract_characteristics(self, parser: TemplateParser) -> TemplateCharacteristics:
        """
        Extract detailed characteristics from the template.
        
        Args:
            parser: TemplateParser instance
            
        Returns:
            TemplateCharacteristics object
        """
        chars = TemplateCharacteristics()
        
        # Analyze visual hierarchy
        chars.visual_hierarchy = self._analyze_visual_hierarchy(parser)
        
        # Analyze spacing preferences
        chars.spacing_prefs = self._analyze_spacing(parser)
        
        # Analyze color usage
        chars.color_usage = self._analyze_color_usage(parser)
        
        # Analyze typography
        chars.typography = self._analyze_typography(parser)
        
        # Analyze layout patterns
        chars.layout_patterns = self._analyze_layout_patterns(parser)
        
        # Determine content optimization hints
        chars.content_hints = self._determine_content_hints(parser, chars)
        
        return chars
    
    def _analyze_visual_hierarchy(self, parser: TemplateParser) -> Dict[str, float]:
        """Analyze the visual hierarchy of the template."""
        hierarchy = {
            "title_prominence": 0.0,
            "content_density": 0.0,
            "white_space_ratio": 0.0,
            "layout_complexity": 0.0,
        }
        
        # Analyze title prominence
        title_sizes = []
        body_sizes = []
        
        for ph_style in parser.template_style.placeholder_styles.values():
            if ph_style.placeholder_type == 1:  # TITLE
                if ph_style.default_font and ph_style.default_font.size:
                    title_sizes.append(ph_style.default_font.size)
            elif ph_style.placeholder_type == 2:  # BODY
                if ph_style.default_font and ph_style.default_font.size:
                    body_sizes.append(ph_style.default_font.size)
        
        if title_sizes and body_sizes:
            avg_title = sum(title_sizes) / len(title_sizes)
            avg_body = sum(body_sizes) / len(body_sizes)
            # Calculate prominence as ratio
            if avg_body > 0:
                ratio = avg_title / avg_body
                # Normalize to 0-1 scale (1.5x to 3x range)
                hierarchy["title_prominence"] = min(1.0, max(0.0, (ratio - 1.5) / 1.5))
        
        # Analyze content density and white space
        total_area = 0
        placeholder_area = 0
        placeholder_counts = []
        
        for layout in parser.prs.slide_layouts:
            slide_area = parser.prs.slide_width * parser.prs.slide_height
            total_area += slide_area
            
            layout_placeholder_area = 0
            placeholder_count = 0
            
            for placeholder in layout.placeholders:
                ph_area = placeholder.width * placeholder.height
                layout_placeholder_area += ph_area
                placeholder_count += 1
            
            placeholder_area += layout_placeholder_area
            placeholder_counts.append(placeholder_count)
        
        if total_area > 0:
            # White space ratio
            hierarchy["white_space_ratio"] = 1.0 - (placeholder_area / total_area)
            
            # Content density (inverse of white space, adjusted)
            hierarchy["content_density"] = min(1.0, placeholder_area / total_area * 1.5)
        
        # Layout complexity based on placeholder count
        if placeholder_counts:
            avg_placeholders = sum(placeholder_counts) / len(placeholder_counts)
            # Normalize (2-6 placeholders range)
            hierarchy["layout_complexity"] = min(1.0, max(0.0, (avg_placeholders - 2) / 4))
        
        return hierarchy
    
    def _analyze_spacing(self, parser: TemplateParser) -> Dict[str, str]:
        """Analyze spacing preferences in the template."""
        spacing = {
            "margin_size": "normal",
            "line_spacing": "normal",
            "bullet_spacing": "normal",
            "element_padding": "normal",
        }
        
        # Analyze margins by checking placeholder positions
        margins = []
        slide_width = parser.prs.slide_width
        slide_height = parser.prs.slide_height
        
        for layout in parser.prs.slide_layouts:
            for placeholder in layout.placeholders:
                # Calculate margins as percentage of slide size
                left_margin = placeholder.left / slide_width
                top_margin = placeholder.top / slide_height
                right_margin = (slide_width - (placeholder.left + placeholder.width)) / slide_width
                bottom_margin = (slide_height - (placeholder.top + placeholder.height)) / slide_height
                
                margins.extend([left_margin, top_margin, right_margin, bottom_margin])
        
        if margins:
            avg_margin = sum(margins) / len(margins)
            if avg_margin < 0.05:
                spacing["margin_size"] = "tight"
            elif avg_margin > 0.15:
                spacing["margin_size"] = "generous"
            else:
                spacing["margin_size"] = "normal"
        
        # Analyze element padding based on placeholder sizes
        placeholder_sizes = []
        for layout in parser.prs.slide_layouts:
            for placeholder in layout.placeholders:
                size_ratio = (placeholder.width * placeholder.height) / (slide_width * slide_height)
                placeholder_sizes.append(size_ratio)
        
        if placeholder_sizes:
            avg_size = sum(placeholder_sizes) / len(placeholder_sizes)
            if avg_size < 0.15:
                spacing["element_padding"] = "minimal"
            elif avg_size > 0.35:
                spacing["element_padding"] = "generous"
            else:
                spacing["element_padding"] = "normal"
        
        # Line and bullet spacing would require deeper text frame analysis
        # Using heuristics based on template style
        if parser.template_style.master_font and parser.template_style.master_font.size:
            font_size = parser.template_style.master_font.size
            if font_size < 12:
                spacing["line_spacing"] = "tight"
                spacing["bullet_spacing"] = "compact"
            elif font_size > 16:
                spacing["line_spacing"] = "loose"
                spacing["bullet_spacing"] = "spacious"
        
        return spacing
    
    def _analyze_color_usage(self, parser: TemplateParser) -> Dict[str, Any]:
        """Analyze color usage in the template."""
        color_usage = {
            "color_count": len(parser.palette),
            "vibrancy": "neutral",
            "contrast_level": "medium",
            "monochrome": False,
        }
        
        # Analyze color vibrancy
        saturations = []
        luminances = []
        
        for color_hex in parser.palette.values():
            if color_hex.startswith("#"):
                r, g, b = self._hex_to_rgb(color_hex)
                # Calculate saturation and luminance
                max_rgb = max(r, g, b) / 255.0
                min_rgb = min(r, g, b) / 255.0
                
                # Saturation
                if max_rgb > 0:
                    saturation = (max_rgb - min_rgb) / max_rgb
                    saturations.append(saturation)
                
                # Luminance
                luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
                luminances.append(luminance)
        
        # Determine vibrancy
        if saturations:
            avg_saturation = sum(saturations) / len(saturations)
            if avg_saturation < 0.3:
                color_usage["vibrancy"] = "muted"
            elif avg_saturation > 0.6:
                color_usage["vibrancy"] = "vibrant"
            else:
                color_usage["vibrancy"] = "neutral"
        
        # Check for monochrome
        if saturations and all(s < 0.1 for s in saturations):
            color_usage["monochrome"] = True
        
        # Determine contrast level
        if luminances and len(luminances) >= 2:
            contrast = max(luminances) - min(luminances)
            if contrast < 0.3:
                color_usage["contrast_level"] = "low"
            elif contrast > 0.7:
                color_usage["contrast_level"] = "high"
            else:
                color_usage["contrast_level"] = "medium"
        
        return color_usage
    
    def _analyze_typography(self, parser: TemplateParser) -> Dict[str, Any]:
        """Analyze typography in the template."""
        typography = {
            "font_variety": 1,
            "font_style": "sans-serif",
            "font_weight_range": "normal",
            "decorative_fonts": False,
        }
        
        # Collect all fonts
        fonts = set()
        weights = set()
        
        # Theme fonts
        if parser.template_style.theme_fonts:
            fonts.update(parser.template_style.theme_fonts.values())
        
        # Placeholder fonts
        for ph_style in parser.template_style.placeholder_styles.values():
            if ph_style.default_font:
                if ph_style.default_font.name:
                    fonts.add(ph_style.default_font.name)
                if ph_style.default_font.weight:
                    weights.add(ph_style.default_font.weight)
        
        typography["font_variety"] = len(fonts)
        
        # Determine font style
        serif_fonts = {"Times New Roman", "Georgia", "Garamond", "Palatino", "Baskerville"}
        sans_serif_fonts = {"Arial", "Calibri", "Helvetica", "Segoe UI", "Open Sans"}
        decorative_fonts = {"Comic Sans MS", "Papyrus", "Brush Script", "Impact"}
        
        has_serif = any(font in serif_fonts for font in fonts)
        has_sans_serif = any(font in sans_serif_fonts for font in fonts)
        has_decorative = any(font in decorative_fonts for font in fonts)
        
        if has_decorative:
            typography["decorative_fonts"] = True
            typography["font_style"] = "mixed"
        elif has_serif and has_sans_serif:
            typography["font_style"] = "mixed"
        elif has_serif:
            typography["font_style"] = "serif"
        else:
            typography["font_style"] = "sans-serif"
        
        # Determine weight range
        if "bold" in weights and "normal" in weights:
            typography["font_weight_range"] = "varied"
        elif "bold" in weights:
            typography["font_weight_range"] = "bold"
        elif "light" in weights:
            typography["font_weight_range"] = "light"
        else:
            typography["font_weight_range"] = "normal"
        
        return typography
    
    def _analyze_layout_patterns(self, parser: TemplateParser) -> Dict[str, bool]:
        """Analyze layout patterns in the template."""
        patterns = {
            "grid_based": False,
            "asymmetric": False,
            "multi_column": False,
            "image_heavy": False,
        }
        
        # Check for multi-column layouts
        if "two_column" in parser.layout_map or "three_column" in parser.layout_map:
            patterns["multi_column"] = True
        
        # Check for image-heavy design
        image_layout_count = sum(
            1 for layout_type in parser.layout_map.keys()
            if "image" in layout_type.lower()
        )
        if image_layout_count >= 2:
            patterns["image_heavy"] = True
        
        # Check for grid-based alignment
        positions = []
        for layout in parser.prs.slide_layouts:
            for placeholder in layout.placeholders:
                positions.append((placeholder.left, placeholder.top))
        
        if positions:
            # Check if positions align to a grid
            x_positions = [p[0] for p in positions]
            y_positions = [p[1] for p in positions]
            
            # Simple grid detection: check if positions cluster
            unique_x = len(set(x_positions))
            unique_y = len(set(y_positions))
            
            if unique_x < len(x_positions) / 2 and unique_y < len(y_positions) / 2:
                patterns["grid_based"] = True
            
            # Check for asymmetry
            slide_center_x = parser.prs.slide_width / 2
            left_count = sum(1 for x in x_positions if x < slide_center_x * 0.4)
            right_count = sum(1 for x in x_positions if x > slide_center_x * 1.6)
            
            if abs(left_count - right_count) > len(positions) * 0.3:
                patterns["asymmetric"] = True
        
        return patterns
    
    def _determine_content_hints(
        self,
        parser: TemplateParser,
        chars: TemplateCharacteristics
    ) -> Dict[str, Any]:
        """Determine content optimization hints based on analysis."""
        hints = {
            "optimal_bullet_count": 5,
            "optimal_word_count": 50,
            "supports_hierarchy": True,
            "supports_visuals": True,
        }
        
        # Adjust bullet count based on density
        if chars.visual_hierarchy["content_density"] < 0.3:
            hints["optimal_bullet_count"] = 3  # Minimalist
        elif chars.visual_hierarchy["content_density"] > 0.7:
            hints["optimal_bullet_count"] = 7  # Dense
        else:
            hints["optimal_bullet_count"] = 5  # Normal
        
        # Adjust word count based on white space
        if chars.visual_hierarchy["white_space_ratio"] > 0.6:
            hints["optimal_word_count"] = 30  # Lots of white space
        elif chars.visual_hierarchy["white_space_ratio"] < 0.3:
            hints["optimal_word_count"] = 80  # Little white space
        else:
            hints["optimal_word_count"] = 50  # Normal
        
        # Check hierarchy support
        max_bullet_levels = 0
        for ph_style in parser.template_style.placeholder_styles.values():
            if ph_style.bullet_styles:
                levels = {bullet.indent_level for bullet in ph_style.bullet_styles}
                max_bullet_levels = max(max_bullet_levels, len(levels))
        
        hints["supports_hierarchy"] = max_bullet_levels >= 2
        
        # Check visual support
        hints["supports_visuals"] = chars.layout_patterns["image_heavy"]
        
        return hints
    
    def _detect_design_pattern(
        self,
        chars: TemplateCharacteristics,
        parser: TemplateParser
    ) -> DesignPatternAnalysis:
        """
        Detect the design pattern based on characteristics.
        
        Args:
            chars: Template characteristics
            parser: TemplateParser instance
            
        Returns:
            DesignPatternAnalysis with detected pattern
        """
        pattern_scores = {
            DesignPattern.MINIMALIST: 0.0,
            DesignPattern.CORPORATE: 0.0,
            DesignPattern.CREATIVE: 0.0,
            DesignPattern.ACADEMIC: 0.0,
            DesignPattern.TECHNICAL: 0.0,
            DesignPattern.PLAYFUL: 0.0,
            DesignPattern.ELEGANT: 0.0,
            DesignPattern.MODERN: 0.0,
            DesignPattern.CLASSIC: 0.0,
            DesignPattern.BOLD: 0.0,
        }
        
        # Score MINIMALIST pattern
        if chars.visual_hierarchy["white_space_ratio"] > 0.5:
            pattern_scores[DesignPattern.MINIMALIST] += 0.3
        if chars.visual_hierarchy["content_density"] < 0.4:
            pattern_scores[DesignPattern.MINIMALIST] += 0.3
        if chars.color_usage["color_count"] <= 4:
            pattern_scores[DesignPattern.MINIMALIST] += 0.2
        if chars.color_usage["vibrancy"] == "muted":
            pattern_scores[DesignPattern.MINIMALIST] += 0.2
        
        # Score CORPORATE pattern
        if chars.typography["font_style"] == "sans-serif":
            pattern_scores[DesignPattern.CORPORATE] += 0.2
        if chars.spacing_prefs["margin_size"] == "normal":
            pattern_scores[DesignPattern.CORPORATE] += 0.2
        if chars.layout_patterns["grid_based"]:
            pattern_scores[DesignPattern.CORPORATE] += 0.3
        if not chars.typography["decorative_fonts"]:
            pattern_scores[DesignPattern.CORPORATE] += 0.3
        
        # Score CREATIVE pattern
        if chars.layout_patterns["asymmetric"]:
            pattern_scores[DesignPattern.CREATIVE] += 0.3
        if chars.color_usage["vibrancy"] == "vibrant":
            pattern_scores[DesignPattern.CREATIVE] += 0.3
        if chars.typography["font_variety"] > 2:
            pattern_scores[DesignPattern.CREATIVE] += 0.2
        if chars.typography["decorative_fonts"]:
            pattern_scores[DesignPattern.CREATIVE] += 0.2
        
        # Score ACADEMIC pattern
        if chars.typography["font_style"] == "serif":
            pattern_scores[DesignPattern.ACADEMIC] += 0.3
        if chars.visual_hierarchy["content_density"] > 0.6:
            pattern_scores[DesignPattern.ACADEMIC] += 0.3
        if chars.spacing_prefs["margin_size"] == "tight":
            pattern_scores[DesignPattern.ACADEMIC] += 0.2
        if chars.content_hints["optimal_bullet_count"] >= 6:
            pattern_scores[DesignPattern.ACADEMIC] += 0.2
        
        # Score TECHNICAL pattern
        if chars.layout_patterns["grid_based"]:
            pattern_scores[DesignPattern.TECHNICAL] += 0.2
        if chars.color_usage["monochrome"]:
            pattern_scores[DesignPattern.TECHNICAL] += 0.3
        if chars.typography["font_style"] == "sans-serif":
            pattern_scores[DesignPattern.TECHNICAL] += 0.2
        if chars.visual_hierarchy["layout_complexity"] > 0.6:
            pattern_scores[DesignPattern.TECHNICAL] += 0.3
        
        # Score PLAYFUL pattern
        if chars.typography["decorative_fonts"]:
            pattern_scores[DesignPattern.PLAYFUL] += 0.4
        if chars.color_usage["vibrancy"] == "vibrant":
            pattern_scores[DesignPattern.PLAYFUL] += 0.3
        if chars.layout_patterns["asymmetric"]:
            pattern_scores[DesignPattern.PLAYFUL] += 0.3
        
        # Score ELEGANT pattern
        if chars.typography["font_style"] == "serif":
            pattern_scores[DesignPattern.ELEGANT] += 0.2
        if chars.visual_hierarchy["white_space_ratio"] > 0.5:
            pattern_scores[DesignPattern.ELEGANT] += 0.3
        if chars.spacing_prefs["margin_size"] == "generous":
            pattern_scores[DesignPattern.ELEGANT] += 0.3
        if chars.color_usage["vibrancy"] == "muted":
            pattern_scores[DesignPattern.ELEGANT] += 0.2
        
        # Score MODERN pattern
        if chars.typography["font_style"] == "sans-serif":
            pattern_scores[DesignPattern.MODERN] += 0.2
        if chars.layout_patterns["asymmetric"]:
            pattern_scores[DesignPattern.MODERN] += 0.2
        if chars.color_usage["contrast_level"] == "high":
            pattern_scores[DesignPattern.MODERN] += 0.3
        if chars.visual_hierarchy["title_prominence"] > 0.7:
            pattern_scores[DesignPattern.MODERN] += 0.3
        
        # Score CLASSIC pattern
        if chars.typography["font_style"] in ["serif", "mixed"]:
            pattern_scores[DesignPattern.CLASSIC] += 0.3
        if chars.layout_patterns["grid_based"]:
            pattern_scores[DesignPattern.CLASSIC] += 0.2
        if chars.spacing_prefs["margin_size"] == "normal":
            pattern_scores[DesignPattern.CLASSIC] += 0.2
        if not chars.layout_patterns["asymmetric"]:
            pattern_scores[DesignPattern.CLASSIC] += 0.3
        
        # Score BOLD pattern
        if chars.typography["font_weight_range"] in ["bold", "varied"]:
            pattern_scores[DesignPattern.BOLD] += 0.3
        if chars.color_usage["contrast_level"] == "high":
            pattern_scores[DesignPattern.BOLD] += 0.3
        if chars.visual_hierarchy["title_prominence"] > 0.8:
            pattern_scores[DesignPattern.BOLD] += 0.4
        
        # Find the highest scoring pattern
        primary_pattern = max(pattern_scores.items(), key=lambda x: x[1])
        
        # Find secondary patterns (score > 0.5 and not primary)
        secondary_patterns = [
            pattern for pattern, score in pattern_scores.items()
            if score > 0.5 and pattern != primary_pattern[0]
        ]
        
        # Sort secondary patterns by score
        secondary_patterns.sort(key=lambda p: pattern_scores[p], reverse=True)
        
        return DesignPatternAnalysis(
            primary_pattern=primary_pattern[0],
            confidence=min(1.0, primary_pattern[1]),  # Cap at 1.0
            secondary_patterns=secondary_patterns[:2],  # Top 2 secondary patterns
            characteristics={}  # Will be filled by caller
        )
    
    def _hex_to_rgb(self, hex_color: str) -> tuple:
        """Convert hex color to RGB tuple."""
        hex_color = hex_color.lstrip("#")
        if len(hex_color) == 3:
            hex_color = "".join([c*2 for c in hex_color])
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
    
    def get_design_pattern(self, template_path: str) -> Optional[DesignPattern]:
        """
        Simple interface to get the primary design pattern.
        
        Args:
            template_path: Path to the template
            
        Returns:
            Primary DesignPattern or None on error
        """
        try:
            analysis = self.analyze_template(template_path)
            return analysis.primary_pattern
        except Exception as e:
            logger.error(f"Failed to get design pattern: {e}")
            return None
    
    def get_content_optimization_hints(
        self,
        template_path: str
    ) -> Dict[str, Any]:
        """
        Get content optimization hints for a template.
        
        Args:
            template_path: Path to the template
            
        Returns:
            Dictionary of content hints
        """
        try:
            analysis = self.analyze_template(template_path)
            return analysis.characteristics.get("content_hints", {
                "optimal_bullet_count": 5,
                "optimal_word_count": 50,
                "supports_hierarchy": True,
                "supports_visuals": True,
            })
        except Exception as e:
            logger.error(f"Failed to get content hints: {e}")
            return {
                "optimal_bullet_count": 5,
                "optimal_word_count": 50,
                "supports_hierarchy": True,
                "supports_visuals": True,
            }