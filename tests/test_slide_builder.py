"""Tests for :mod:`open_lilli.slide_builder`."""

from unittest.mock import Mock

from open_lilli.models import BulletItem, SlidePlan
from open_lilli.slide_builder import SlideBuilder
from open_lilli.template_parser import TemplateParser


def create_bulleted_slide(count: int, *, layout_id: int = 1) -> SlidePlan:
    return SlidePlan(
        index=0,
        slide_type="content",
        title="Deep Dive",
        bullets=[f"Key point {i}" for i in range(count)],
        layout_id=layout_id,
    )


def test_builder_splits_long_bullet_list() -> None:
    """A lengthy bullet list should be divided into multiple slides."""

    template_parser = Mock(spec=TemplateParser)
    template_parser.get_layout_index.side_effect = lambda layout: {
        "content": 1,
        "two_column": 3,
    }.get(layout, 1)

    builder = SlideBuilder(
        template_parser,
        max_lines_per_slide=10,
        avg_chars_per_line=40,
        overflow_layout="two_column",
    )

    slides = builder.build([create_bulleted_slide(20)])

    assert len(slides) == 2
    # Ensure sequential indices were reassigned
    assert [slide.index for slide in slides] == [0, 1]

    # No resulting slide should exceed the configured line threshold
    for slide in slides:
        assert builder._estimate_total_lines(slide) <= builder.max_lines_per_slide

    # Verify the overflow layout is applied to the second slide
    assert slides[1].layout_id == template_parser.get_layout_index("two_column")
    assert slides[1].slide_type == "two_column"


def test_builder_preserves_hierarchy_when_splitting() -> None:
    """Splitting should keep bullet hierarchy information intact."""

    slide = SlidePlan(
        index=0,
        slide_type="content",
        title="Strategy",
        bullets=[],
        bullet_hierarchy=[
            BulletItem(text="Objective", level=0),
            BulletItem(text="Tactic A", level=1),
            BulletItem(text="Tactic B", level=1),
            BulletItem(text="Timeline", level=0),
            BulletItem(text="Owner", level=0),
        ],
    )

    builder = SlideBuilder(
        max_lines_per_slide=3,
        avg_chars_per_line=30,
    )

    slides = builder.build([slide])

    assert len(slides) == 2

    # Hierarchical bullet metadata should remain
    assert slides[0].bullet_hierarchy[0].text == "Objective"
    assert slides[0].bullet_hierarchy[1].level == 1
    assert slides[1].bullet_hierarchy[0].text == "Timeline"
    assert slides[1].bullet_hierarchy[0].level == 0

    # Title annotations make the split explicit
    assert slides[0].title.endswith("(Part 1)")
    assert slides[1].title.endswith("(Part 2)")

    # Speaker notes guide presenters across the split deck
    assert "continue" in slides[0].speaker_notes.lower()
    assert "final" in slides[1].speaker_notes.lower()

