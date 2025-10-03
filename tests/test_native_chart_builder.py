"""Tests for the native PowerPoint chart builder (T-51)."""

import pytest
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE_TYPE

from open_lilli.models import ChartType, NativeChartData
from open_lilli.native_chart_builder import NativeChartBuilder


@pytest.fixture
def chart_config() -> NativeChartData:
    """Create a reusable chart configuration for tests."""
    return NativeChartData(
        chart_type=ChartType.COLUMN,
        title="Quarterly Revenue",
        categories=["Q1", "Q2", "Q3", "Q4"],
        series=[
            {"name": "2023", "values": [100, 120, 150, 170]},
            {"name": "2024", "values": [110, 130, 160, 190]},
        ],
        x_axis_title="Quarter",
        y_axis_title="Revenue ($M)",
        has_legend=True,
        has_data_labels=True,
        use_template_colors=True,
    )


def test_create_native_chart_adds_chart_shape(chart_config: NativeChartData) -> None:
    """Creating a native chart should add a chart shape to the slide."""
    presentation = Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[5])

    builder = NativeChartBuilder()
    success = builder.create_native_chart(slide, chart_config)

    assert success is True
    charts = [shape for shape in slide.shapes if shape.shape_type == MSO_SHAPE_TYPE.CHART]
    assert charts, "Expected chart shape to be added to the slide"

    chart = charts[0].chart
    assert chart.chart_title.text_frame.text == chart_config.title


def test_create_chart_in_placeholder_uses_placeholder(chart_config: NativeChartData) -> None:
    """Charts should be inserted via the placeholder when provided."""
    presentation = Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[1])  # Title and Content
    placeholder = slide.placeholders[1]

    builder = NativeChartBuilder()
    success = builder.create_chart_in_placeholder(slide, chart_config, placeholder)

    assert success is True
    charts = [shape for shape in slide.shapes if shape.shape_type == MSO_SHAPE_TYPE.CHART]
    assert charts, "Expected chart shape to be added via placeholder"


def test_apply_template_colors_from_palette(chart_config: NativeChartData) -> None:
    """Series colors should reflect the template palette when provided."""
    presentation = Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[5])

    class DummyTemplateParser:
        def __init__(self) -> None:
            self.palette = {
                "acc1": "#FF0000",
                "acc2": "#00FF00",
                "acc3": "#0000FF",
            }

    builder = NativeChartBuilder(DummyTemplateParser())
    builder.create_native_chart(slide, chart_config)

    chart = next(
        shape.chart for shape in slide.shapes if shape.shape_type == MSO_SHAPE_TYPE.CHART
    )
    first_series_color = chart.series[0].format.fill.fore_color.rgb
    second_series_color = chart.series[1].format.fill.fore_color.rgb

    assert first_series_color == RGBColor(0xFF, 0x00, 0x00)
    assert second_series_color == RGBColor(0x00, 0xFF, 0x00)


def test_validate_chart_config_detects_mismatch(chart_config: NativeChartData) -> None:
    """Validation should flag mismatched series lengths."""
    problematic = chart_config.model_copy()
    problematic.series = [{"name": "Broken", "values": [1, 2]}]

    builder = NativeChartBuilder()
    issues = builder.validate_chart_config(problematic)

    assert any("doesn't match categories count" in issue for issue in issues)


def test_convert_legacy_chart_data_returns_native_data() -> None:
    """Legacy chart payloads should convert into NativeChartData objects."""
    builder = NativeChartBuilder()
    legacy_payload = {
        "type": "bar",
        "title": "Legacy Chart",
        "categories": ["A", "B"],
        "values": [5, 10],
    }

    native_chart = builder.convert_legacy_chart_data(legacy_payload)

    assert isinstance(native_chart, NativeChartData)
    assert native_chart.chart_type == ChartType.COLUMN
    assert native_chart.series[0]["values"] == [5, 10]
