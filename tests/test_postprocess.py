"""Unit tests for the postprocess module."""

import unittest
from unittest.mock import MagicMock, patch, PropertyMock
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from pptx.enum.shapes import MSO_SHAPE, PP_PLACEHOLDER
# Create alias for backward compatibility
MSO_SHAPE_TYPE = MSO_SHAPE
from pptx.util import Inches
from open_lilli.postprocess import PostProcessor, postprocess_presentation_file


class TestPostProcessor(unittest.TestCase):
    """Test cases for PostProcessor class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.processor = PostProcessor(
            keep_empty_title=True,
            verbose=False
        )
    
    def test_init_default(self):
        """Test default initialization."""
        processor = PostProcessor()
        self.assertEqual(processor.whitelist_shape_types, set())
        self.assertTrue(processor.keep_empty_title)
        self.assertFalse(processor.verbose)
    
    def test_init_with_whitelist(self):
        """Test initialization with whitelisted shape types."""
        from pptx.enum.shapes import MSO_SHAPE_TYPE
        # Use actual shape type constants
        whitelist = {MSO_SHAPE_TYPE.PICTURE, MSO_SHAPE_TYPE.CHART}
        processor = PostProcessor(whitelist_shape_types=whitelist)
        self.assertEqual(processor.whitelist_shape_types, whitelist)
    
    def test_is_placeholder_empty_with_text(self):
        """Test empty check for placeholder with text."""
        shape = MagicMock()
        shape.text_frame = MagicMock()
        shape.text_frame.text = "Some content"
        
        result = self.processor._is_placeholder_empty(shape)
        self.assertFalse(result)
    
    def test_is_placeholder_empty_without_text(self):
        """Test empty check for placeholder without text."""
        shape = MagicMock()
        shape.text_frame = MagicMock()
        shape.text_frame.text = "   "  # Only whitespace
        shape.text = None  # No direct text attribute
        shape.image = None  # No image
        
        result = self.processor._is_placeholder_empty(shape)
        self.assertTrue(result)
    
    def test_is_placeholder_empty_picture_with_image(self):
        """Test empty check for picture placeholder with image."""
        shape = MagicMock()
        shape.image = MagicMock()  # Has an image
        shape.text_frame = None
        
        result = self.processor._is_placeholder_empty(shape)
        self.assertFalse(result)
    
    def test_is_placeholder_empty_picture_without_image(self):
        """Test empty check for picture placeholder without image."""
        shape = MagicMock()
        shape.placeholder_format = MagicMock()
        shape.placeholder_format.type = PP_PLACEHOLDER.PICTURE
        shape.image = None  # No image
        shape.text_frame = None
        shape.text = None
        
        result = self.processor._is_placeholder_empty(shape)
        self.assertTrue(result)
    
    def test_is_title_placeholder(self):
        """Test title placeholder detection."""
        shape = MagicMock()
        shape.placeholder_format = MagicMock()
        shape.placeholder_format.type = PP_PLACEHOLDER.TITLE
        
        result = self.processor._is_title_placeholder(shape)
        self.assertTrue(result)
        
        # Test with center title
        shape.placeholder_format.type = PP_PLACEHOLDER.CENTER_TITLE
        result = self.processor._is_title_placeholder(shape)
        self.assertTrue(result)
        
        # Test with non-title placeholder
        shape.placeholder_format.type = PP_PLACEHOLDER.BODY
        result = self.processor._is_title_placeholder(shape)
        self.assertFalse(result)
    
    def test_hide_placeholder_visibility(self):
        """Test hiding placeholder by setting visibility."""
        shape = MagicMock()
        shape.visible = True
        
        result = self.processor._hide_placeholder(shape)
        self.assertTrue(result)
        self.assertFalse(shape.visible)
    
    def test_hide_placeholder_position(self):
        """Test hiding placeholder by moving off-slide."""
        shape = MagicMock()
        del shape.visible  # No visible attribute
        shape.left = Inches(1)
        shape.top = Inches(1)
        
        result = self.processor._hide_placeholder(shape)
        self.assertTrue(result)
        self.assertEqual(shape.left, Inches(-20))
        self.assertEqual(shape.top, Inches(-20))
    
    def test_hide_placeholder_size(self):
        """Test hiding placeholder by minimizing size."""
        shape = MagicMock()
        del shape.visible  # No visible attribute
        del shape.left  # No position attributes
        del shape.top
        shape.width = Inches(3)
        shape.height = Inches(2)
        
        result = self.processor._hide_placeholder(shape)
        self.assertTrue(result)
        self.assertEqual(shape.width, Inches(0.01))
        self.assertEqual(shape.height, Inches(0.01))
    
    def test_remove_non_placeholder_shapes(self):
        """Test removing non-placeholder shapes from slide."""
        from pptx.enum.shapes import MSO_SHAPE_TYPE
        
        # Create mock slide with shapes
        slide = MagicMock()
        
        # Shape 1: Placeholder (should be kept)
        shape1 = MagicMock()
        shape1.is_placeholder = True
        shape1.element = MagicMock()
        
        # Shape 2: Non-placeholder (should be removed)
        shape2 = MagicMock()
        shape2.is_placeholder = False
        shape2.shape_type = MSO_SHAPE.RECTANGLE
        shape2.element = MagicMock()
        shape2.element.getparent = MagicMock()
        parent2 = MagicMock()
        shape2.element.getparent.return_value = parent2
        
        # Shape 3: Non-placeholder but whitelisted (should be kept)
        shape3 = MagicMock()
        shape3.is_placeholder = False
        shape3.shape_type = MSO_SHAPE_TYPE.PICTURE
        shape3.element = MagicMock()
        
        slide.shapes = [shape1, shape2, shape3]
        
        # Create processor with whitelist
        processor = PostProcessor(
            whitelist_shape_types={MSO_SHAPE_TYPE.PICTURE}
        )
        
        # Test removal
        count = processor._remove_non_placeholder_shapes(slide)
        
        self.assertEqual(count, 1)  # Only shape2 should be removed
        parent2.remove.assert_called_once_with(shape2.element)
    
    def test_handle_empty_placeholders(self):
        """Test handling of empty placeholders."""
        slide = MagicMock()
        
        # Shape 1: Non-empty placeholder
        shape1 = MagicMock()
        shape1.is_placeholder = True
        shape1.text_frame = MagicMock()
        shape1.text_frame.text = "Content"
        shape1.text = None
        shape1.image = None
        
        # Shape 2: Empty placeholder (should be hidden)
        shape2 = MagicMock()
        shape2.is_placeholder = True
        shape2.text_frame = MagicMock()
        shape2.text_frame.text = ""
        shape2.text = None
        shape2.image = None
        shape2.visible = True
        shape2.placeholder_format = MagicMock()
        shape2.placeholder_format.type = PP_PLACEHOLDER.BODY
        
        # Shape 3: Empty title placeholder (should be kept if configured)
        shape3 = MagicMock()
        shape3.is_placeholder = True
        shape3.text_frame = MagicMock()
        shape3.text_frame.text = ""
        shape3.text = None
        shape3.image = None
        shape3.placeholder_format = MagicMock()
        shape3.placeholder_format.type = PP_PLACEHOLDER.TITLE
        
        slide.shapes = [shape1, shape2, shape3]
        
        # Test with keep_empty_title=True
        processor = PostProcessor(keep_empty_title=True)
        hidden, deleted = processor._handle_empty_placeholders(slide)
        
        self.assertEqual(hidden, 1)  # Only shape2 should be hidden
        self.assertEqual(deleted, 0)
        self.assertFalse(shape2.visible)
    
    def test_process_slide(self):
        """Test processing a single slide."""
        slide = MagicMock()
        
        # Create mock shapes
        shapes = []
        for i in range(5):
            shape = MagicMock()
            shapes.append(shape)
        
        slide.shapes = shapes
        
        # Mock the internal methods
        with patch.object(self.processor, '_remove_non_placeholder_shapes', return_value=2):
            with patch.object(self.processor, '_handle_empty_placeholders', return_value=(3, 0)):
                stats = self.processor.process_slide(slide, 0)
        
        self.assertEqual(stats['slide_index'], 0)
        self.assertEqual(stats['non_placeholders_removed'], 2)
        self.assertEqual(stats['empty_placeholders_hidden'], 3)
        self.assertEqual(stats['empty_placeholders_deleted'], 0)
        self.assertEqual(stats['shapes_before'], 5)
        self.assertEqual(stats['shapes_after'], 5)
    
    def test_process_presentation(self):
        """Test processing entire presentation."""
        prs = MagicMock()
        
        # Create mock slides
        slides = []
        for i in range(3):
            slide = MagicMock()
            slide.shapes = [MagicMock() for _ in range(4)]
            slides.append(slide)
        
        prs.slides = slides
        
        # Mock process_slide to return different stats for each slide
        def mock_process_slide(slide, idx, *args):
            return {
                'slide_index': idx,
                'non_placeholders_removed': idx + 1,
                'empty_placeholders_hidden': idx,
                'empty_placeholders_deleted': 0,
                'shapes_before': 4,
                'shapes_after': 3
            }
        
        with patch.object(self.processor, 'process_slide', side_effect=mock_process_slide):
            stats = self.processor.process_presentation(prs)
        
        self.assertEqual(stats['slides_processed'], 3)
        self.assertEqual(stats['non_placeholders_removed'], 6)  # 1+2+3
        self.assertEqual(stats['empty_placeholders_hidden'], 3)  # 0+1+2
        self.assertEqual(stats['empty_placeholders_deleted'], 0)
        self.assertEqual(len(stats['details']), 3)
    
    def test_get_shape_info(self):
        """Test getting shape information string."""
        shape = MagicMock()
        shape.name = "Test Shape"
        shape.shape_type = MSO_SHAPE_TYPE.RECTANGLE
        shape.is_placeholder = False
        shape.text_frame = MagicMock()
        shape.text_frame.text = "Sample text content that is very long and should be truncated"
        
        info = self.processor._get_shape_info(shape)
        
        self.assertIn("name='Test Shape'", info)
        self.assertIn("is_placeholder=False", info)
        self.assertIn("text='Sample text content", info)
        self.assertIn("...'", info)  # Text should be truncated
    
    def test_get_placeholder_info(self):
        """Test getting placeholder information string."""
        shape = MagicMock()
        shape.name = "Title Placeholder"
        shape.placeholder_format = MagicMock()
        shape.placeholder_format.type = PP_PLACEHOLDER.TITLE
        
        info = self.processor._get_placeholder_info(shape)
        
        self.assertIn("name='Title Placeholder'", info)
        self.assertIn("type=TITLE", info)
    
    def test_get_placeholder_type_name(self):
        """Test getting human-readable placeholder type names."""
        self.assertEqual(self.processor._get_placeholder_type_name(1), "TITLE")
        self.assertEqual(self.processor._get_placeholder_type_name(2), "BODY")
        self.assertEqual(self.processor._get_placeholder_type_name(17), "PICTURE")
        self.assertEqual(self.processor._get_placeholder_type_name(999), "UNKNOWN(999)")


class TestPostprocessPresentationFile(unittest.TestCase):
    """Test cases for postprocess_presentation_file function."""
    
    @patch('open_lilli.postprocess.Presentation')
    @patch('open_lilli.postprocess.PostProcessor')
    def test_postprocess_file_default_output(self, mock_processor_class, mock_presentation_class):
        """Test post-processing file with default output path."""
        # Setup mocks
        mock_prs = MagicMock()
        mock_presentation_class.return_value = mock_prs
        
        mock_processor = MagicMock()
        mock_processor_class.return_value = mock_processor
        mock_processor.process_presentation.return_value = {
            'slides_processed': 5,
            'non_placeholders_removed': 10,
            'empty_placeholders_hidden': 3,
            'empty_placeholders_deleted': 0
        }
        
        # Call function
        stats = postprocess_presentation_file(
            input_path="test.pptx",
            output_path=None  # Should use input path
        )
        
        # Verify
        mock_presentation_class.assert_called_once_with("test.pptx")
        mock_prs.save.assert_called_once_with("test.pptx")
        self.assertEqual(stats['slides_processed'], 5)
    
    @patch('open_lilli.postprocess.Presentation')
    @patch('open_lilli.postprocess.PostProcessor')
    def test_postprocess_file_custom_output(self, mock_processor_class, mock_presentation_class):
        """Test post-processing file with custom output path."""
        # Setup mocks
        mock_prs = MagicMock()
        mock_presentation_class.return_value = mock_prs
        
        mock_processor = MagicMock()
        mock_processor_class.return_value = mock_processor
        mock_processor.process_presentation.return_value = {
            'slides_processed': 3,
            'non_placeholders_removed': 5,
            'empty_placeholders_hidden': 2,
            'empty_placeholders_deleted': 1
        }
        
        # Call function
        stats = postprocess_presentation_file(
            input_path="input.pptx",
            output_path="output.pptx",
            remove_non_placeholders=True,
            hide_empty_placeholders=True,
            keep_empty_title=False,
            verbose=True
        )
        
        # Verify
        mock_presentation_class.assert_called_once_with("input.pptx")
        mock_prs.save.assert_called_once_with("output.pptx")
        
        # Check PostProcessor initialization
        mock_processor_class.assert_called_once_with(
            whitelist_shape_types=None,
            keep_empty_title=False,
            verbose=True
        )
        
        # Check process_presentation call
        mock_processor.process_presentation.assert_called_once_with(
            mock_prs,
            remove_non_placeholders=True,
            hide_empty_placeholders=True
        )
        
        self.assertEqual(stats['slides_processed'], 3)


if __name__ == '__main__':
    unittest.main()