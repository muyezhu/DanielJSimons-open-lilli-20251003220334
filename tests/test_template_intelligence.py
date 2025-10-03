"""Tests for TemplateIntelligenceEngine (T-102)."""

from types import SimpleNamespace

from open_lilli.models import FontInfo, PlaceholderStyleInfo, TemplateStyle, DensityPreference
from open_lilli.template_intelligence import TemplateIntelligenceEngine


def build_template_style():
    return TemplateStyle(
        master_font=FontInfo(name="Arial", size=12.0, color="#222222"),
        placeholder_styles={
            1: PlaceholderStyleInfo(
                placeholder_type=1,
                type_name="TITLE",
                default_font=FontInfo(name="Arial", size=32.0, color="#222222"),
                fill_color="#FFFFFF",
            ),
            2: PlaceholderStyleInfo(
                placeholder_type=2,
                type_name="BODY",
                default_font=FontInfo(name="Arial", size=18.0, color="#333333"),
                fill_color="#FFFFFF",
            ),
        },
    )


def build_parser(placeholder_counts, area_ratios, palette):
    layouts = [f"layout_{i}" for i in range(len(placeholder_counts))]

    def analyze(layout_name):
        index = layouts.index(layout_name)
        width = 100.0
        height = area_ratios[index] * 100.0
        return {
            "total_placeholders": placeholder_counts[index],
            "placeholder_details": [
                {
                    "position": {
                        "left": 0,
                        "top": 0,
                        "width": width,
                        "height": height,
                    }
                }
            ],
        }

    return SimpleNamespace(
        list_available_layouts=lambda: layouts,
        analyze_layout_placeholders=analyze,
        get_slide_size=lambda: (100.0, 100.0),
        palette=palette,
        template_style=build_template_style(),
    )


class TestTemplateIntelligenceEngine:
    """Ensure design pattern inference returns meaningful results."""

    def test_returns_minimal_pattern(self):
        parser = build_parser([2, 3], [0.2, 0.25], {"lt1": "#FFFFFF", "dk1": "#111111", "acc1": "#3366FF"})
        pattern = TemplateIntelligenceEngine(parser).analyze()

        assert pattern.density_preference == DensityPreference.MINIMAL
        assert pattern.recommended_max_bullets <= 4

    def test_returns_balanced_pattern(self):
        parser = build_parser(
            [4, 5],
            [0.45, 0.5],
            {
                "lt1": "#FFFFFF",
                "dk1": "#000000",
                "acc1": "#3366FF",
                "acc2": "#FF9933",
                "acc3": "#339966",
            },
        )
        pattern = TemplateIntelligenceEngine(parser).analyze()

        assert pattern.density_preference == DensityPreference.BALANCED
        assert pattern.recommended_max_bullets >= 5

    def test_returns_rich_pattern(self):
        parser = build_parser(
            [6, 7],
            [0.7, 0.75],
            {
                "lt1": "#FFFFFF",
                "dk1": "#000000",
                "acc1": "#3366FF",
                "acc2": "#FF9933",
                "acc3": "#339966",
                "acc4": "#CC3333",
                "acc5": "#6633CC",
            },
        )
        pattern = TemplateIntelligenceEngine(parser).analyze()

        assert pattern.density_preference == DensityPreference.RICH
        assert pattern.recommended_max_bullets >= 6
