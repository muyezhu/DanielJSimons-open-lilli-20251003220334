"""Template compatibility checks (T-101)."""

from __future__ import annotations

import logging
import re
from typing import List

from .models import (
    FontInfo,
    IssueSeverity,
    PlaceholderStyleInfo,
    TemplateCompatibilityIssue,
    TemplateCompatibilityReport,
    TemplateStyle,
)

logger = logging.getLogger(__name__)

HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{6})$")


class TemplateCompatibilityChecker:
    """Evaluate whether a template is safe to use with Open Lilli (T-101)."""

    REQUIRED_LAYOUTS = {"title", "content", "section"}
    REQUIRED_PLACEHOLDER_GROUPS = {
        "title": {1, 13},
        "body": {2, 7},
    }

    def __init__(self, template_parser):
        self.template_parser = template_parser

    def run(self) -> TemplateCompatibilityReport:
        """Run all compatibility checks and return a report."""

        issues: List[TemplateCompatibilityIssue] = []

        issues.extend(self._check_required_layouts())
        issues.extend(self._check_placeholder_styles())
        issues.extend(self._check_color_palette())
        issues.extend(self._check_contrast())

        error_count = sum(1 for issue in issues if issue.severity == IssueSeverity.ERROR)
        warning_count = sum(
            1 for issue in issues if issue.severity == IssueSeverity.WARNING
        )

        if not issues:
            logger.info("Template compatibility checks passed with no issues")
        else:
            logger.warning(
                "Template compatibility detected %s issues (%s errors, %s warnings)",
                len(issues),
                error_count,
                warning_count,
            )

        return TemplateCompatibilityReport(
            issues=issues,
            error_count=error_count,
            warning_count=warning_count,
        )

    # -- Internal checks -------------------------------------------------

    def _check_required_layouts(self) -> List[TemplateCompatibilityIssue]:
        layout_map = getattr(self.template_parser, "layout_map", {})
        missing = sorted(self.REQUIRED_LAYOUTS - set(layout_map.keys()))

        if not missing:
            return []

        logger.debug("Missing required layouts: %s", missing)

        return [
            TemplateCompatibilityIssue(
                severity=IssueSeverity.ERROR,
                message=f"Required layout '{layout}' is missing from the template",
                suggestion="Add a matching layout or provide an alias in the template",
            )
            for layout in missing
        ]

    def _check_placeholder_styles(self) -> List[TemplateCompatibilityIssue]:
        style: TemplateStyle = getattr(self.template_parser, "template_style", None)
        if not style:
            return [
                TemplateCompatibilityIssue(
                    severity=IssueSeverity.ERROR,
                    message="Template style information is unavailable",
                    suggestion="Ensure the template contains placeholder definitions",
                )
            ]

        placeholder_styles = style.placeholder_styles
        issues: List[TemplateCompatibilityIssue] = []

        for group_name, placeholder_types in self.REQUIRED_PLACEHOLDER_GROUPS.items():
            if not any(pt in placeholder_styles for pt in placeholder_types):
                issues.append(
                    TemplateCompatibilityIssue(
                        severity=IssueSeverity.ERROR,
                        message=f"Template is missing {group_name} placeholder styles",
                        suggestion="Define styles for standard title and body placeholders",
                    )
                )

        return issues

    def _check_color_palette(self) -> List[TemplateCompatibilityIssue]:
        palette = getattr(self.template_parser, "palette", {}) or {}
        issues: List[TemplateCompatibilityIssue] = []

        for name, value in palette.items():
            if not value:
                issues.append(
                    TemplateCompatibilityIssue(
                        severity=IssueSeverity.WARNING,
                        message=f"Theme color '{name}' is undefined",
                        suggestion="Assign a hex value in the template theme",
                    )
                )
            elif not HEX_COLOR_RE.match(value):
                issues.append(
                    TemplateCompatibilityIssue(
                        severity=IssueSeverity.ERROR,
                        message=f"Theme color '{name}' has invalid value '{value}'",
                        suggestion="Use standard #RRGGBB hex colors",
                    )
                )

        accent_colors = {
            value.lower()
            for key, value in palette.items()
            if key.lower().startswith("acc") and HEX_COLOR_RE.match(value or "")
        }

        if len(accent_colors) < 3:
            issues.append(
                TemplateCompatibilityIssue(
                    severity=IssueSeverity.WARNING,
                    message="Template defines fewer than 3 accent colors",
                    suggestion="Expand the accent palette to improve visual variety",
                )
            )

        return issues

    def _check_contrast(self) -> List[TemplateCompatibilityIssue]:
        style: TemplateStyle = getattr(self.template_parser, "template_style", None)
        if not style:
            return []

        issues: List[TemplateCompatibilityIssue] = []

        for placeholder_style in style.placeholder_styles.values():
            issue = self._evaluate_placeholder_contrast(placeholder_style, style.master_font)
            if issue:
                issues.append(issue)

        return issues

    # -- Helper methods --------------------------------------------------

    def _evaluate_placeholder_contrast(
        self, placeholder_style: PlaceholderStyleInfo, master_font: FontInfo | None
    ) -> TemplateCompatibilityIssue | None:
        text_color = self._resolve_font_color(placeholder_style, master_font)
        fill_color = placeholder_style.fill_color or "#FFFFFF"

        if not HEX_COLOR_RE.match(text_color) or not HEX_COLOR_RE.match(fill_color):
            return None

        contrast_ratio = self._calculate_contrast_ratio(text_color, fill_color)

        if contrast_ratio >= 4.5:
            return None

        severity = IssueSeverity.ERROR if contrast_ratio < 3.0 else IssueSeverity.WARNING
        readable_ratio = f"{contrast_ratio:.2f}"
        logger.debug(
            "Low contrast detected for placeholder %s: ratio %s",
            placeholder_style.type_name,
            readable_ratio,
        )

        return TemplateCompatibilityIssue(
            severity=severity,
            message=(
                f"Placeholder '{placeholder_style.type_name}' has insufficient contrast "
                f"between text ({text_color}) and fill ({fill_color})"
            ),
            suggestion="Adjust either the text or background color to meet WCAG 2.1 AA",
        )

    @staticmethod
    def _resolve_font_color(
        placeholder_style: PlaceholderStyleInfo, master_font: FontInfo | None
    ) -> str:
        font_color = None
        if placeholder_style.default_font and placeholder_style.default_font.color:
            font_color = placeholder_style.default_font.color
        elif master_font and master_font.color:
            font_color = master_font.color
        else:
            font_color = "#000000"

        if font_color and not font_color.startswith("#") and HEX_COLOR_RE.match(
            f"#{font_color}"
        ):
            font_color = f"#{font_color}"

        return font_color

    @staticmethod
    def _calculate_contrast_ratio(foreground: str, background: str) -> float:
        fg_luminance = TemplateCompatibilityChecker._relative_luminance(foreground)
        bg_luminance = TemplateCompatibilityChecker._relative_luminance(background)

        lighter = max(fg_luminance, bg_luminance)
        darker = min(fg_luminance, bg_luminance)

        return (lighter + 0.05) / (darker + 0.05)

    @staticmethod
    def _relative_luminance(color: str) -> float:
        r, g, b = TemplateCompatibilityChecker._hex_to_rgb(color)
        rgb = [
            channel / 255.0 for channel in (r, g, b)
        ]

        def adjust(value: float) -> float:
            return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4

        r_lin, g_lin, b_lin = (adjust(v) for v in rgb)
        return 0.2126 * r_lin + 0.7152 * g_lin + 0.0722 * b_lin

    @staticmethod
    def _hex_to_rgb(color: str) -> tuple[int, int, int]:
        color = color.lstrip("#")
        return tuple(int(color[i : i + 2], 16) for i in (0, 2, 4))


__all__ = [
    "TemplateCompatibilityChecker",
]
