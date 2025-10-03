"""Template intelligence engine for deriving design patterns (T-102)."""

from __future__ import annotations

import logging
import statistics
from typing import Dict, Iterable, List

from .models import DesignPattern, DensityPreference, TemplateStyle

logger = logging.getLogger(__name__)


class TemplateIntelligenceEngine:
    """Analyze templates to infer design patterns (visual hierarchy, spacing)."""

    def __init__(self, template_parser):
        self.template_parser = template_parser

    def analyze(self) -> DesignPattern:
        """Derive a DesignPattern from the associated template parser."""

        layout_metrics = self._collect_layout_metrics()
        whitespace_ratio = self._estimate_whitespace(layout_metrics)
        avg_placeholder_count = (
            statistics.mean(m["placeholder_count"] for m in layout_metrics)
            if layout_metrics
            else 0.0
        )

        density_preference, density_multiplier, pattern_name = self._infer_density(
            whitespace_ratio, avg_placeholder_count
        )

        palette = getattr(self.template_parser, "palette", {}) or {}
        accent_usage, accent_colors = self._analyze_accent_colors(palette)

        template_style: TemplateStyle | None = getattr(
            self.template_parser, "template_style", None
        )
        primary_text_color = self._resolve_primary_text_color(template_style, palette)
        background_brightness = self._classify_background_brightness(palette)

        recommended_max_bullets = max(3, int(round(5 * density_multiplier)))

        logger.debug(
            "Template intelligence derived pattern '%s' (density=%s, whitespace=%.2f)",
            pattern_name,
            density_preference.value,
            whitespace_ratio,
        )

        return DesignPattern(
            name=pattern_name,
            density_preference=density_preference,
            accent_color_usage=accent_usage,
            whitespace_ratio=min(max(whitespace_ratio, 0.0), 1.0),
            density_multiplier=density_multiplier,
            recommended_max_bullets=recommended_max_bullets,
            primary_text_color=primary_text_color,
            background_brightness=background_brightness,
            recommended_accent_colors=accent_colors,
        )

    # -- Metric collection -------------------------------------------------

    def _collect_layout_metrics(self) -> List[Dict[str, float]]:
        layout_metrics: List[Dict[str, float]] = []

        slide_width, slide_height = self._safe_slide_size()
        slide_area = slide_width * slide_height if slide_width and slide_height else None

        for layout_type in self.template_parser.list_available_layouts():
            try:
                placeholder_analysis = self.template_parser.analyze_layout_placeholders(
                    layout_type
                )
            except Exception as exc:  # pragma: no cover - defensive logging
                logger.debug("Failed to analyze layout %s: %s", layout_type, exc)
                continue

            placeholder_count = placeholder_analysis.get("total_placeholders", 0)
            placeholder_area_ratio = 0.0

            if slide_area and placeholder_analysis.get("placeholder_details"):
                area_sum = 0.0
                for details in placeholder_analysis["placeholder_details"]:
                    position = details.get("position", {})
                    width = position.get("width")
                    height = position.get("height")
                    if width and height:
                        area_sum += float(width) * float(height)
                placeholder_area_ratio = min(area_sum / slide_area, 1.0)

            layout_metrics.append(
                {
                    "layout_type": layout_type,
                    "placeholder_count": float(placeholder_count),
                    "placeholder_area_ratio": placeholder_area_ratio,
                }
            )

        return layout_metrics

    def _safe_slide_size(self) -> tuple[float, float]:
        try:
            width, height = self.template_parser.get_slide_size()
            return float(width), float(height)
        except Exception:  # pragma: no cover - fallback path
            return 0.0, 0.0

    def _estimate_whitespace(self, layout_metrics: Iterable[Dict[str, float]]) -> float:
        area_ratios = [metric.get("placeholder_area_ratio", 0.0) for metric in layout_metrics]
        if not area_ratios:
            return 0.5
        average_area = statistics.mean(area_ratios)
        return max(0.0, 1.0 - average_area)

    # -- Density heuristics ------------------------------------------------

    def _infer_density(
        self, whitespace_ratio: float, avg_placeholder_count: float
    ) -> tuple[DensityPreference, float, str]:
        if whitespace_ratio >= 0.6 or avg_placeholder_count <= 3:
            return DensityPreference.MINIMAL, 0.6, "Minimalist"
        if whitespace_ratio <= 0.35 or avg_placeholder_count >= 6:
            return DensityPreference.RICH, 1.2, "Information Dense"
        return DensityPreference.BALANCED, 1.0, "Balanced"

    # -- Palette heuristics ------------------------------------------------

    def _analyze_accent_colors(self, palette: Dict[str, str]) -> tuple[str, List[str]]:
        accents = [
            value
            for key, value in palette.items()
            if key.lower().startswith("acc") and isinstance(value, str)
        ]
        normalized = [color.upper() for color in accents if self._looks_like_hex(color)]
        unique_colors = sorted({color for color in normalized})

        if len(unique_colors) <= 2:
            usage = "minimal"
        elif len(unique_colors) >= 5:
            usage = "vibrant"
        else:
            usage = "balanced"

        return usage, unique_colors[:6]

    def _resolve_primary_text_color(
        self, template_style: TemplateStyle | None, palette: Dict[str, str]
    ) -> str | None:
        if template_style and template_style.master_font and template_style.master_font.color:
            return template_style.master_font.color
        return palette.get("dk1") or palette.get("dk2")

    def _classify_background_brightness(self, palette: Dict[str, str]) -> str:
        light_color = palette.get("lt1")
        dark_color = palette.get("dk1")

        if not light_color or not dark_color:
            return "mixed"

        try:
            light_lum = self._relative_luminance(light_color)
            dark_lum = self._relative_luminance(dark_color)
        except ValueError:  # pragma: no cover - invalid palette data
            return "mixed"

        return "light" if light_lum > dark_lum else "dark"

    # -- Utility -----------------------------------------------------------

    @staticmethod
    def _looks_like_hex(color: str) -> bool:
        if not isinstance(color, str):
            return False
        color = color.strip()
        if not color.startswith("#"):
            return False
        return len(color) == 7 and all(c in "0123456789ABCDEFabcdef" for c in color[1:])

    @staticmethod
    def _relative_luminance(color: str) -> float:
        if not TemplateIntelligenceEngine._looks_like_hex(color):
            raise ValueError("Invalid color")

        color = color.lstrip("#")
        r = int(color[0:2], 16) / 255.0
        g = int(color[2:4], 16) / 255.0
        b = int(color[4:6], 16) / 255.0

        def adjust(component: float) -> float:
            return component / 12.92 if component <= 0.03928 else ((component + 0.055) / 1.055) ** 2.4

        r_lin, g_lin, b_lin = (adjust(r), adjust(g), adjust(b))
        return 0.2126 * r_lin + 0.7152 * g_lin + 0.0722 * b_lin


__all__ = [
    "TemplateIntelligenceEngine",
]
