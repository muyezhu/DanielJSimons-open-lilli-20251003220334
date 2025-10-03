"""Accessibility utilities for presentations."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from pptx.enum.dml import MSO_FILL, MSO_THEME_COLOR
from pptx.enum.shapes import MSO_SHAPE_TYPE

from .models import SlidePlan, StyleValidationConfig

logger = logging.getLogger(__name__)


class AccessibilityAdvisor:
    """Provides accessibility helpers such as alt-text, contrast and reading order."""

    THEME_COLOR_MAP: Dict[MSO_THEME_COLOR, str] = {
        MSO_THEME_COLOR.ACCENT_1: "acc1",
        MSO_THEME_COLOR.ACCENT_2: "acc2",
        MSO_THEME_COLOR.ACCENT_3: "acc3",
        MSO_THEME_COLOR.ACCENT_4: "acc4",
        MSO_THEME_COLOR.ACCENT_5: "acc5",
        MSO_THEME_COLOR.ACCENT_6: "acc6",
        MSO_THEME_COLOR.DARK_1: "dk1",
        MSO_THEME_COLOR.DARK_2: "dk2",
        MSO_THEME_COLOR.LIGHT_1: "lt1",
        MSO_THEME_COLOR.LIGHT_2: "lt2",
        MSO_THEME_COLOR.BACKGROUND_1: "background",
        MSO_THEME_COLOR.BACKGROUND_2: "background",
        MSO_THEME_COLOR.TEXT_1: "dk1",
        MSO_THEME_COLOR.TEXT_2: "dk2",
    }

    def __init__(self, template_parser) -> None:  # type: ignore[override]
        self.template_parser = template_parser

    # ------------------------------------------------------------------
    # Alt text helpers
    # ------------------------------------------------------------------
    def generate_alt_text(
        self,
        visual_type: str,
        slide_plan: Optional[SlidePlan] = None,
        source_path: Optional[Union[str, Path]] = None,
        chart_data: Optional[Any] = None
    ) -> str:
        """Generate contextual alt text for a visual element."""

        descriptors: List[str] = []

        if slide_plan and slide_plan.title:
            descriptors.append(slide_plan.title.strip())

        if visual_type == "image":
            if slide_plan and slide_plan.image_query:
                descriptors.append(slide_plan.image_query.strip())
            descriptors.append("illustrative image")
        elif visual_type == "chart":
            chart_description = self._describe_chart(chart_data)
            if chart_description:
                descriptors.append(chart_description)
            descriptors.append("data visualization")
        elif visual_type == "process_flow":
            descriptors.append("process flow diagram")
        else:
            descriptors.append(f"{visual_type} visual")

        if source_path:
            filename = Path(source_path).stem.replace("_", " ")
            if filename and filename not in descriptors:
                descriptors.append(filename)

        alt_text = ", ".join(dict.fromkeys(filter(None, descriptors)))
        alt_text = alt_text.strip()
        if not alt_text:
            alt_text = f"{visual_type.capitalize()} illustration"

        if len(alt_text) > 250:
            alt_text = f"{alt_text[:247].rstrip()}..."

        return alt_text

    def assign_alt_text(self, shape, alt_text: Optional[str]) -> None:
        """Assign generated alt text to the provided shape if possible."""

        if not shape or not alt_text:
            return

        try:
            shape.alt_text = alt_text
            logger.debug("Assigned alt text: %s", alt_text)
        except Exception as exc:  # pragma: no cover - defensive
            logger.debug("Could not assign alt text: %s", exc)

    # ------------------------------------------------------------------
    # Reading order helpers
    # ------------------------------------------------------------------
    def enforce_reading_order(self, slide) -> None:
        """Ensure shapes appear in top-to-bottom reading order."""

        try:
            candidates = [
                shape for shape in slide.shapes
                if self._is_reading_order_candidate(shape)
            ]

            sorted_shapes = sorted(
                candidates,
                key=lambda shp: getattr(shp, "top", 0)
            )

            sp_tree = slide.shapes._spTree  # pylint: disable=protected-access
            for shape in sorted_shapes:
                element = shape._element  # pylint: disable=protected-access
                sp_tree.remove(element)
                sp_tree.append(element)

        except Exception as exc:  # pragma: no cover - defensive
            logger.debug("Failed to enforce reading order: %s", exc)

    # ------------------------------------------------------------------
    # Contrast evaluation
    # ------------------------------------------------------------------
    def evaluate_slide_accessibility(
        self,
        slide,
        slide_index: int,
        validation_config: StyleValidationConfig
    ) -> List[Dict[str, Union[str, float, int]]]:
        """Evaluate a slide for accessibility issues."""

        issues: List[Dict[str, Union[str, float, int]]] = []

        for shape in slide.shapes:
            if self._is_visual_shape(shape):
                alt_text = getattr(shape, "alt_text", "")
                if not alt_text or not alt_text.strip():
                    issues.append({
                        "type": "missing_alt_text",
                        "description": "Non-decorative visual is missing alt text",
                        "slide_index": slide_index
                    })

            if (validation_config.enforce_contrast_ratio and
                    self._is_textual_shape(shape)):
                issues.extend(
                    self._check_shape_contrast(
                        shape,
                        slide_index,
                        validation_config.min_contrast_ratio
                    )
                )

        return issues

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _describe_chart(self, chart_data: Optional[Any]) -> Optional[str]:
        if chart_data is None:
            return None

        title = None
        chart_type = None

        if isinstance(chart_data, dict):
            title = chart_data.get("title") or chart_data.get("chart_title")
            chart_type = chart_data.get("type") or chart_data.get("chart_type")
        else:
            title = getattr(chart_data, "title", None)
            chart_type = getattr(chart_data, "chart_type", None)
            if hasattr(chart_type, "value"):
                chart_type = chart_type.value

        parts = []
        if chart_type:
            parts.append(f"{str(chart_type).replace('_', ' ')} chart")
        if title:
            parts.append(title)

        if isinstance(chart_data, dict):
            categories = chart_data.get("categories")
        else:
            categories = getattr(chart_data, "categories", None)

        if categories:
            preview = ", ".join(str(cat) for cat in categories[:3])
            parts.append(f"key categories: {preview}")

        if not parts:
            return None

        return ", ".join(parts)

    def _is_visual_shape(self, shape) -> bool:
        shape_type = getattr(shape, "shape_type", None)
        if shape_type == MSO_SHAPE_TYPE.PICTURE:
            return True
        if shape_type == MSO_SHAPE_TYPE.CHART:
            return True
        if hasattr(shape, "has_chart") and shape.has_chart:
            return True
        if hasattr(shape, "has_table") and shape.has_table:
            return True
        return False

    def _is_textual_shape(self, shape) -> bool:
        if not hasattr(shape, "text_frame") or not shape.text_frame:
            return False
        text = shape.text_frame.text
        return bool(text and text.strip())

    def _is_reading_order_candidate(self, shape) -> bool:
        return (
            self._is_textual_shape(shape) or
            (self._is_visual_shape(shape) and bool(getattr(shape, "alt_text", "")))
        )

    def _check_shape_contrast(
        self,
        shape,
        slide_index: int,
        minimum_ratio: float
    ) -> List[Dict[str, Union[str, float, int]]]:
        background_hex = self._infer_background_color(shape)
        if not background_hex:
            return []

        text_colors = self._collect_text_colors(shape)
        issues: List[Dict[str, Union[str, float, int]]] = []

        for color_hex in text_colors:
            if not color_hex:
                continue
            ratio = self._calculate_contrast_ratio(color_hex, background_hex)
            if ratio < minimum_ratio:
                issues.append({
                    "type": "contrast",
                    "description": (
                        f"Text color {color_hex} and background {background_hex} "
                        f"have insufficient contrast ({ratio:.2f}:1)"
                    ),
                    "slide_index": slide_index,
                    "actual": round(ratio, 2),
                    "expected": minimum_ratio
                })

        return issues

    def _collect_text_colors(self, shape) -> List[str]:
        colors: List[str] = []
        template_style = getattr(self.template_parser, "template_style", None)

        placeholder_color = None
        placeholder_type = None
        if hasattr(shape, "placeholder_format") and shape.placeholder_format:
            placeholder_type = shape.placeholder_format.type
            if template_style and placeholder_type is not None:
                placeholder_style = template_style.get_placeholder_style(placeholder_type)
                if placeholder_style and placeholder_style.default_font:
                    placeholder_color = placeholder_style.default_font.color

        default_color = None
        if template_style and template_style.master_font:
            default_color = template_style.master_font.color

        for paragraph in shape.text_frame.paragraphs:
            for run in paragraph.runs:
                color_hex = self._extract_run_color(run)
                if not color_hex and placeholder_color:
                    color_hex = placeholder_color
                if not color_hex and default_color:
                    color_hex = default_color
                if color_hex:
                    colors.append(color_hex)

        # Preserve order but remove duplicates
        return list(dict.fromkeys(colors))

    def _extract_run_color(self, run) -> Optional[str]:
        font = getattr(run, "font", None)
        if not font or not hasattr(font, "color"):
            return None

        color_format = font.color
        if color_format is None:
            return None

        explicit = self._color_to_hex(color_format)
        if explicit:
            return explicit

        theme_color = getattr(color_format, "theme_color", None)
        if theme_color is not None:
            return self._theme_to_hex(theme_color)

        return None

    def _infer_background_color(self, shape) -> Optional[str]:
        fill = getattr(shape, "fill", None)
        if not fill:
            return self._default_background_color()

        try:
            fill_type = getattr(fill, "type", None)
            if fill_type == MSO_FILL.BACKGROUND:
                return self._default_background_color()

            if fill_type == MSO_FILL.SOLID:
                hex_color = self._color_to_hex(fill.fore_color)
                if hex_color:
                    return hex_color
                theme_color = getattr(fill.fore_color, "theme_color", None)
                if theme_color is not None:
                    themed = self._theme_to_hex(theme_color)
                    if themed:
                        return themed

        except Exception as exc:  # pragma: no cover - defensive
            logger.debug("Failed to infer background color: %s", exc)

        return self._default_background_color()

    def _default_background_color(self) -> Optional[str]:
        palette = getattr(self.template_parser, "palette", {}) or {}
        return (
            palette.get("background") or
            palette.get("lt1") or
            palette.get("dk1") or
            "#FFFFFF"
        )

    def _color_to_hex(self, color_format) -> Optional[str]:
        try:
            rgb = getattr(color_format, "rgb", None)
            if rgb:
                channels = tuple(rgb)
                return "#{:02X}{:02X}{:02X}".format(*channels)
        except Exception:  # pragma: no cover - defensive
            pass
        return None

    def _theme_to_hex(self, theme_color) -> Optional[str]:
        palette = getattr(self.template_parser, "palette", {}) or {}
        key = self.THEME_COLOR_MAP.get(theme_color)
        if key and key in palette:
            return palette[key]
        return None

    def _calculate_contrast_ratio(self, foreground_hex: str, background_hex: str) -> float:
        fg_lum = self._relative_luminance(foreground_hex)
        bg_lum = self._relative_luminance(background_hex)
        lighter = max(fg_lum, bg_lum)
        darker = min(fg_lum, bg_lum)
        return (lighter + 0.05) / (darker + 0.05)

    def _relative_luminance(self, hex_color: str) -> float:
        r, g, b = self._hex_to_rgb(hex_color)
        return (
            self._channel_luminance(r) * 0.2126 +
            self._channel_luminance(g) * 0.7152 +
            self._channel_luminance(b) * 0.0722
        )

    @staticmethod
    def _hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
        hex_color = hex_color.lstrip('#')
        if len(hex_color) != 6:
            return (255, 255, 255)
        return tuple(int(hex_color[i:i + 2], 16) for i in (0, 2, 4))

    @staticmethod
    def _channel_luminance(value: int) -> float:
        channel = value / 255.0
        if channel <= 0.03928:
            return channel / 12.92
        return ((channel + 0.055) / 1.055) ** 2.4

