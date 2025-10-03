import unittest
from unittest.mock import MagicMock, patch
from open_lilli.slide_planner import SlidePlanner
from open_lilli.models import Outline, SlidePlan, GenerationConfig, ContentFitConfig
from open_lilli.template_parser import TemplateParser

class TestSlideSplitting(unittest.TestCase):

    def setUp(self):
        """Set up a mock template parser and a slide planner for tests."""
        self.mock_template_parser = MagicMock(spec=TemplateParser)
        self.mock_template_parser.layout_map = {
            'title': 0,
            'content': 1,
            'two_column': 2,
        }
        self.mock_template_parser.get_layout_index.side_effect = lambda x: self.mock_template_parser.layout_map.get(x)
        self.mock_template_parser.get_layout_type_by_id.side_effect = lambda x: [k for k, v in self.mock_template_parser.layout_map.items() if v == x][0]
        self.mock_template_parser.list_available_layouts.return_value = list(self.mock_template_parser.layout_map.keys())
        
        # Mock the presentation object within the parser
        mock_prs = MagicMock()
        mock_prs.slide_layouts = [MagicMock(), MagicMock(), MagicMock()] # 3 layouts
        self.mock_template_parser.prs = mock_prs
        self.mock_template_parser.template_style = None

        # ContentFitConfig with a low threshold to ensure splitting
        self.content_fit_config = ContentFitConfig(
            characters_per_line=50,
            lines_per_placeholder=8,
            split_threshold=1.2, # Lower threshold to trigger splitting easily
            font_tune_threshold=1.1,
            rewrite_threshold=1.15
        )

        self.slide_planner = SlidePlanner(
            template_parser=self.mock_template_parser,
            content_fit_config=self.content_fit_config,
            enable_ml_layouts=False  # Disable ML for predictability
        )

    def test_long_bullet_list_causes_slide_split(self):
        """
        Verify that a slide with a long bullet list is automatically split
        into multiple slides based on content density analysis.
        """
        # An outline with one slide that has 20 bullet points
        long_bullet_list = [f"This is bullet point number {i+1} in a very long list." for i in range(20)]
        
        outline = Outline(
            title="Test Presentation",
            slides=[
                SlidePlan(
                    index=0,
                    slide_type="content",
                    title="A Very Long List of Points",
                    bullets=long_bullet_list
                )
            ]
        )

        # A generation config that would not split based on bullet count alone
        # (max_bullets is higher than the number of bullets on the split slides)
        config = GenerationConfig(max_bullets_per_slide=15)

        # Plan the slides
        planned_slides = self.slide_planner.plan_slides(outline, config)

        # Assert that the slide was split
        self.assertGreater(len(planned_slides), 1, "The slide should have been split into multiple slides.")

        # Assert that the titles of the new slides are updated
        self.assertIn("(Part 1)", planned_slides[0].title)
        self.assertIn("(Part 2)", planned_slides[1].title)

        # Assert that the total number of bullets across all slides is correct
        total_bullets = sum(len(s.get_bullet_texts()) for s in planned_slides)
        self.assertEqual(total_bullets, 20, "All original bullets should be preserved across the split slides.")

if __name__ == '__main__':
    unittest.main()