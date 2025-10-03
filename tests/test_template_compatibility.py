"""Tests for the TemplateCompatibilityChecker (T-101)."""

from types import SimpleNamespace

from open_lilli.models import FontInfo, PlaceholderStyleInfo, TemplateStyle
from open_lilli.template_compatibility import TemplateCompatibilityChecker


def make_template_style(title_color="#000000", body_color="#333333", fill="#FFFFFF"):
    return TemplateStyle(
        master_font=FontInfo(name="Arial", size=12.0, color=title_color),
        placeholder_styles={
            1: PlaceholderStyleInfo(
                placeholder_type=1,
                type_name="TITLE",
                default_font=FontInfo(name="Arial", size=32.0, color=title_color),
                fill_color=fill,
            ),
            2: PlaceholderStyleInfo(
                placeholder_type=2,
                type_name="BODY",
                default_font=FontInfo(name="Arial", size=18.0, color=body_color),
                fill_color=fill,
            ),
        },
    )


class TestTemplateCompatibilityChecker:
    """Validation scenarios for template compatibility."""

    def build_parser(self, **overrides):
        defaults = dict(
            layout_map={"title": 0, "content": 1, "section": 2},
            palette={
                "lt1": "#FFFFFF",
                "dk1": "#000000",
                "acc1": "#3366FF",
                "acc2": "#FF9933",
                "acc3": "#339966",
            },
            template_style=make_template_style(),
        )
        defaults.update(overrides)
        return SimpleNamespace(**defaults)

    def test_reports_missing_required_layout(self):
        parser = self.build_parser(layout_map={"content": 1})
        report = TemplateCompatibilityChecker(parser).run()

        assert not report.is_compatible
        assert any("layout" in issue.message.lower() for issue in report.issues)

    def test_detects_invalid_color_values(self):
        parser = self.build_parser(
            palette={
                "lt1": "#FFFFFF",
                "dk1": "#000000",
                "acc1": "not-a-color",
            }
        )
        report = TemplateCompatibilityChecker(parser).run()

        assert not report.is_compatible
        assert any("invalid" in issue.message.lower() for issue in report.issues)

    def test_flags_low_contrast_placeholders(self):
        style = make_template_style(title_color="#FFFFFF", body_color="#FFFFFF", fill="#FFFFFF")
        parser = self.build_parser(template_style=style)
        report = TemplateCompatibilityChecker(parser).run()

        assert report.error_count >= 1
        assert any("contrast" in issue.message.lower() for issue in report.issues)
