from pathlib import Path

import pytest
from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE, PP_PLACEHOLDER
from pptx.util import Inches

from open_lilli.postprocess import clean_slide, postprocess_presentation


def _find_layout_with_placeholder(presentation: Presentation, placeholder_type: PP_PLACEHOLDER):
    for layout in presentation.slide_layouts:
        for placeholder in layout.placeholders:
            if placeholder.placeholder_format.type == placeholder_type:
                return layout
    pytest.skip(f"Template does not contain placeholder type {placeholder_type}")


def test_clean_slide_removes_free_floating_shapes():
    prs = Presentation()
    blank_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(blank_layout)

    slide.shapes.add_shape(
        MSO_AUTO_SHAPE_TYPE.RECTANGLE, Inches(1), Inches(1), Inches(1), Inches(1)
    )

    assert any(not shape.is_placeholder for shape in slide.shapes)

    clean_slide(slide)

    assert len(slide.shapes) == 0


def test_clean_slide_removes_empty_text_placeholder():
    prs = Presentation()
    title_layout = prs.slide_layouts[0]
    slide = prs.slides.add_slide(title_layout)

    subtitle_placeholder = None
    for placeholder in slide.placeholders:
        if placeholder.placeholder_format.type == PP_PLACEHOLDER.SUBTITLE:
            subtitle_placeholder = placeholder
            break

    if subtitle_placeholder is None:
        pytest.skip("Template does not provide a subtitle placeholder")

    subtitle_placeholder.text = ""

    clean_slide(slide)

    assert not any(
        placeholder.placeholder_format.type == PP_PLACEHOLDER.SUBTITLE
        for placeholder in slide.placeholders
    )


def test_clean_slide_removes_empty_picture_placeholder():
    prs = Presentation()
    layout = _find_layout_with_placeholder(prs, PP_PLACEHOLDER.PICTURE)
    slide = prs.slides.add_slide(layout)

    clean_slide(slide)

    assert not any(
        placeholder.placeholder_format.type == PP_PLACEHOLDER.PICTURE
        for placeholder in slide.placeholders
    )


def test_postprocess_preserves_inserted_pictures(tmp_path: Path):
    prs = Presentation()
    layout = _find_layout_with_placeholder(prs, PP_PLACEHOLDER.PICTURE)
    slide = prs.slides.add_slide(layout)

    picture_placeholder = None
    for placeholder in slide.placeholders:
        if placeholder.placeholder_format.type == PP_PLACEHOLDER.PICTURE:
            picture_placeholder = placeholder
            break

    if picture_placeholder is None:
        pytest.skip("No picture placeholder available to test insertion")

    image_path = tmp_path / "sample.png"
    Image.new("RGB", (50, 50), color="red").save(image_path)

    picture_placeholder.insert_picture(str(image_path))

    postprocess_presentation(prs)

    assert any(
        getattr(shape, "placeholder_format", None)
        and shape.placeholder_format.type == PP_PLACEHOLDER.PICTURE
        for shape in slide.shapes
    )
