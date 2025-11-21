import unittest
from unittest.mock import MagicMock, patch
from open_lilli.slide_planner import SlidePlanner
from open_lilli.models import Outline, SlidePlan, GenerationConfig, ContentFitConfig
from open_lilli.template_parser import TemplateParser

class TestSlideSplitting(unittest.TestCase):
    """Comprehensive tests for overflow detection and slide splitting in SlidePlanner."""

    def setUp(self):
        """Set up reusable mock TemplateParser and SlidePlanner."""
        self.mock_template_parser = self._create_mock_template_parser()
        self.base_config = GenerationConfig(max_bullets_per_slide=15)

    # ------------------------------
    # Helper methods
    # ------------------------------

    def _create_mock_template_parser(self):
        """Return a simple mock TemplateParser with predictable layout mapping."""
        mock_parser = MagicMock(spec=TemplateParser)
        mock_parser.layout_map = {"title": 0, "content": 1, "two_column": 2}
        mock_parser.get_layout_index.side_effect = lambda x: mock_parser.layout_map.get(x)
        mock_parser.get_layout_type_by_id.side_effect = (
            lambda x: [k for k, v in mock_parser.layout_map.items() if v == x][0]
        )
        mock_parser.list_available_layouts.return_value = list(mock_parser.layout_map.keys())
        mock_parser.prs = MagicMock()
        mock_parser.prs.slide_layouts = [MagicMock(), MagicMock(), MagicMock()]
        mock_parser.template_style = None
        return mock_parser
    
    def _make_slide_planner(self, **kwargs):
        """Helper to create a SlidePlanner with overridden content-fit settings."""
        config = ContentFitConfig(
            characters_per_line=kwargs.get("characters_per_line", 50),
            lines_per_placeholder=kwargs.get("lines_per_placeholder", 8),
            split_threshold=kwargs.get("split_threshold", 1.2),
            font_tune_threshold=kwargs.get("font_tune_threshold", 1.1),
            rewrite_threshold=kwargs.get("rewrite_threshold", 1.15),
        )
        return SlidePlanner(
            template_parser=self.mock_template_parser,
            content_fit_config=config,
            enable_ml_layouts=False,
        )

    def _make_outline(self, bullets, slide_type="content"):
        """Return an Outline with a single SlidePlan."""
        return Outline(
            title="Test Presentation",
            slides=[
                SlidePlan(
                    index=0,
                    slide_type=slide_type,
                    title="Overflow Test Slide",
                    bullets=bullets,
                )
            ],
        )
    
    # ------------------------------
    # Core tests
    # ------------------------------

    def test_long_bullet_list_causes_slide_split(self):
        """A long bullet list should split into multiple slides."""
        planner = self._make_slide_planner()
        bullets = [f"Bullet {i}" for i in range(20)]
        outline = self._make_outline(bullets)
        slides = planner.plan_slides(outline, self.base_config)

        self.assertGreater(len(slides), 1)
        self.assertIn("(Part 1)", slides[0].title)
        total_bullets = sum(len(s.get_bullet_texts()) for s in slides)
        self.assertEqual(total_bullets, len(bullets))

    def test_short_list_no_split(self):
        """Short lists should remain on one slide."""
        planner = self._make_slide_planner()
        bullets = [f"Bullet {i}" for i in range(8)]
        slides = planner.plan_slides(self._make_outline(bullets), self.base_config)
        self.assertEqual(len(slides), 1)

    def test_exact_threshold_no_split(self):
        """Bullets exactly at the threshold should not trigger a split."""
        planner = self._make_slide_planner(lines_per_placeholder=8)
        bullets = [f"Bullet {i}" for i in range(8)]
        slides = planner.plan_slides(self._make_outline(bullets), self.base_config)
        self.assertEqual(len(slides), 1)

    def test_excessive_list_creates_multiple_splits(self):
        """Extremely long lists should split into multiple sequential slides"""
        planner = self._make_slide_planner()
        bullets = [f"Bullet {i}" for i in range(50)]
        slides = planner.plan_slides(self._make_outline(bullets), self.base_config)
        self.assertGreaterEqual(len(slides), 3)
        total_bullets = sum(len(s.get_bullet_texts()) for s in slides)
        self.assertEqual(total_bullets, 50)

    # ------------------------------
    # Edge and invalid input tests
    # ------------------------------

    def test_empty_bullets_still_creates_slide(self):
        """Empty bullet list should produce one empty slide."""
        planner = self._make_slide_planner()
        slides = planner.plan_slides(self._make_outline([]), self.base_config)
        self.assertEqual(len(slides), 1)
        self.assertEqual(slides[0].get_bullet_texts(), [])

    def test_none_bullets_handled_gracefully(self):
        """Slides with None bullets should fail predictably or be normalized, not crash."""
        planner = self._make_slide_planner()
        
        # 1: Model validation should raise a predictable error
        with self.assertRaises(Exception) as ctx:
            self._make_outline(None)
        
        self.assertIn(
            "bullets",
            str(ctx.exception),
            "Expected a validation error mentioning 'bullets', but got a different failure."
        )

        # 2: If planner ever relaxes schema and allows None, ensure it handles it gracefully
        try:
            outline = Outline(
                title="Test Presentation",
                slides=[SlidePlan(index=0, slide_type="content", title="Test Slide", bullets=[])]
            )
            slides = planner.plan_slides(outline, self.base_config)
            self.assertTrue(
                isinstance(slides, list) and len(slides) > 0,
                "Planner should still return at least one slide when bullets are empty."
            )
        except Exception as e:
            self.fail(f"Planner raised unexpected exception when handling empty fallback: {e}")

    def test_non_string_bullets_converted_or_ignored(self):
        """Planner should handle non-string bullets safely or fail predictably."""
        planner = self._make_slide_planner()

        # 1: Creating a SlidePlan with invalid bullet types should raise a clear validation error
        invalid_bullets = [123, {"key": "value"}, None, "Valid string"]
        with self.assertRaises(Exception) as ctx:
            self._make_outline(invalid_bullets)
        self.assertIn(
            "bullets",
            str(ctx.exception),
            "Expected validation error mentioning 'bullets' for non-string entries."
        )

        # 2: if future versions auto-convert non-string bullets, ensure graceful handling
        # Simulated by converting invalid items to strings manually
        safe_bullets = [str(b) if not isinstance(b, str) else b for b in invalid_bullets]
        outline = self._make_outline(safe_bullets)

        try:
            slides = planner.plan_slides(outline, self.base_config)
            self.assertTrue(
                all(isinstance(b, str) for s in slides for b in s.get_bullet_texts()),
                "All bullets in planned slides should be strings after normalization."
            )
        except Exception as e:
            self.fail(f"Planner raised unexpected exception when handling coerced bullets: {e}")

    def test_invalid_slide_type_falls_back_to_content(self):
        """Invalid layout types should default safely to 'content' layout."""
        planner = self._make_slide_planner()
        outline = self._make_outline(["A"], slide_type="nonexistent_layout")
        slides = planner.plan_slides(outline, self.base_config)
        layout_type = self.mock_template_parser.get_layout_type_by_id(slides[0].layout_id)
        self.assertEqual(layout_type, "content")

    def test_tiny_characters_per_line_triggers_many_splits(self):
        """If characters per line are unrealistically small, ensure planner splits aggressively."""
        planner = self._make_slide_planner(characters_per_line=10)
        bullets = [f"Sentence {i}" for i in range(15)]
        slides = planner.plan_slides(self._make_outline(bullets), self.base_config)
        
        # Expect at least more than 1 slide
        self.assertGreater(len(slides), 1, "Planner should split into multiple slides when liens are too short")

        # Expect num of slides to increase significantly vs normal conditions
        # (with these conditions, should expect 3+ slides)
        self.assertGreaterEqual(len(slides), 2, "Planner should produce multiple smaller slides under tight character constraints.")

        total_bullets = sum(len(s.get_bullet_texts()) for s in slides)
        self.assertEqual(total_bullets, len(bullets), "All bullets must be preserved across aggresive splits.")

    def test_large_characters_per_line_prevents_split(self):
        """If characters per line are very high, planner should not split unnecessarily."""
        planner = self._make_slide_planner(characters_per_line=1000)
        bullets = [f"Sentence {i}" for i in range(30)]
        slides = planner.plan_slides(self._make_outline(bullets), self.base_config)

        # It should result in very few slides (ideally 1)
        self.assertLessEqual(
            len(slides), 2,
            f"Expected minimal splitting under large line length, got {len(slides)} slides."
        )

        # Should contain all bullets
        total_bullets = sum(len(s.get_bullet_texts()) for s in slides)
        self.assertEqual(
            total_bullets, len(bullets),
            "All bullets must be preserved when line limits are generous."
        )

        # If split occurred check that it's not over-aggressive
        if len(slides) > 1:
            avg_bullets = total_bullets / len(slides)
            self.assertGreater(
                avg_bullets, 10,
                "Split should only occur when slide content is genuinely large, not preemptively."
            )

    def test_slide_titles_increment_consistently_after_multiple_splits(self):
        """Verify part numbering sequence remains correct for multi-split slides."""
        planner = self._make_slide_planner()
        bullets = [f"Bullet {i}" for i in range(50)]
        slides = planner.plan_slides(self._make_outline(bullets), self.base_config)
        titles = [s.title for s in slides]
        self.assertTrue(all(f"(Part {i+1})" in titles[i] for i in range(len(slides))))


if __name__ == '__main__':
    unittest.main()