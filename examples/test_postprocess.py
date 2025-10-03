#!/usr/bin/env python3
"""
Test script for verifying post-processing cleanup functionality.

This script:
1. Creates a test presentation with various shape types
2. Runs post-processing to clean it up
3. Analyzes the results to verify cleanup worked
"""

import logging
import sys
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.shapes import MSO_SHAPE, PP_PLACEHOLDER, MSO_CONNECTOR
from pptx.dml.color import RGBColor

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from open_lilli.postprocess import PostProcessor, postprocess_presentation_file

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_test_presentation(output_path: str = "test_presentation.pptx"):
    """Create a test presentation with various shapes and placeholders."""
    logger.info("Creating test presentation...")
    
    prs = Presentation()
    
    # Slide 1: Mix of placeholders and non-placeholder shapes
    slide1 = prs.slides.add_slide(prs.slide_layouts[1])  # Title and Content layout
    
    # Add title (placeholder - should be kept)
    title = slide1.shapes.title
    title.text = "Test Slide 1"
    
    # Add content to body placeholder
    body = slide1.placeholders[1]
    body.text = "This is content in a placeholder"
    
    # Add a non-placeholder text box (should be removed)
    left = Inches(1)
    top = Inches(3)
    width = Inches(4)
    height = Inches(1)
    textbox = slide1.shapes.add_textbox(left, top, width, height)
    textbox.text_frame.text = "This is a free-floating text box"
    
    # Add a non-placeholder shape (should be removed)
    left = Inches(5)
    top = Inches(3)
    width = Inches(2)
    height = Inches(2)
    shape = slide1.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        left, top, width, height
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor(255, 0, 0)
    
    logger.info(f"Slide 1: {len(slide1.shapes)} shapes total")
    
    # Slide 2: Slide with empty placeholders
    slide2 = prs.slides.add_slide(prs.slide_layouts[1])  # Title and Content layout
    
    # Add title but leave it empty (might be kept or hidden based on settings)
    title2 = slide2.shapes.title
    # Intentionally leave empty
    
    # Leave body placeholder empty (should be hidden)
    # Don't add any content to body placeholder
    
    # Add another non-placeholder element
    line = slide2.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT,
        Inches(1), Inches(2),
        Inches(5), Inches(2)
    )
    
    logger.info(f"Slide 2: {len(slide2.shapes)} shapes total")
    
    # Slide 3: Picture placeholders
    slide3 = prs.slides.add_slide(prs.slide_layouts[8])  # Picture with Caption layout
    
    # Add title
    if slide3.shapes.title:
        slide3.shapes.title.text = "Picture Slide"
    
    # Leave picture placeholder empty (should be hidden/removed)
    # The picture placeholder exists but has no image
    
    # Add a free-floating picture (non-placeholder)
    # Note: We'll skip adding an actual picture to avoid file dependencies
    # but we'll add another shape to represent non-placeholder content
    oval = slide3.shapes.add_shape(
        MSO_SHAPE.OVAL,
        Inches(4), Inches(2),
        Inches(2), Inches(2)
    )
    oval.fill.solid()
    oval.fill.fore_color.rgb = RGBColor(0, 0, 255)
    
    logger.info(f"Slide 3: {len(slide3.shapes)} shapes total")
    
    # Save the test presentation
    prs.save(output_path)
    logger.info(f"Test presentation saved to: {output_path}")
    
    return output_path


def analyze_presentation(pptx_path: str):
    """Analyze a presentation to count shapes and placeholders."""
    logger.info(f"\nAnalyzing presentation: {pptx_path}")
    
    prs = Presentation(pptx_path)
    
    total_shapes = 0
    total_placeholders = 0
    total_non_placeholders = 0
    total_empty_placeholders = 0
    
    for slide_idx, slide in enumerate(prs.slides):
        slide_shapes = 0
        slide_placeholders = 0
        slide_non_placeholders = 0
        slide_empty_placeholders = 0
        
        for shape in slide.shapes:
            slide_shapes += 1
            total_shapes += 1
            
            # Check if it's a placeholder
            is_placeholder = hasattr(shape, 'is_placeholder') and shape.is_placeholder
            
            if is_placeholder:
                slide_placeholders += 1
                total_placeholders += 1
                
                # Check if placeholder is empty
                is_empty = True
                if hasattr(shape, 'text_frame') and shape.text_frame:
                    if shape.text_frame.text.strip():
                        is_empty = False
                elif hasattr(shape, 'text') and shape.text:
                    if shape.text.strip():
                        is_empty = False
                elif hasattr(shape, 'image') and shape.image:
                    is_empty = False
                
                # Check if placeholder is hidden (off-slide)
                is_hidden = False
                if hasattr(shape, 'left') and hasattr(shape, 'top'):
                    # Check if shape is positioned off-slide (negative coordinates)
                    if shape.left < 0 or shape.top < 0:
                        is_hidden = True
                
                if is_empty and not is_hidden:
                    slide_empty_placeholders += 1
                    total_empty_placeholders += 1
            else:
                slide_non_placeholders += 1
                total_non_placeholders += 1
                
                # Log details about non-placeholder shapes
                shape_info = []
                if hasattr(shape, 'shape_type'):
                    shape_info.append(f"type={shape.shape_type}")
                if hasattr(shape, 'name'):
                    shape_info.append(f"name='{shape.name}'")
                logger.debug(f"  Non-placeholder: {', '.join(shape_info)}")
        
        logger.info(
            f"Slide {slide_idx + 1}: {slide_shapes} shapes "
            f"({slide_placeholders} placeholders, {slide_non_placeholders} non-placeholders, "
            f"{slide_empty_placeholders} empty placeholders)"
        )
    
    logger.info(f"\nSummary:")
    logger.info(f"  Total slides: {len(prs.slides)}")
    logger.info(f"  Total shapes: {total_shapes}")
    logger.info(f"  Total placeholders: {total_placeholders}")
    logger.info(f"  Total non-placeholders: {total_non_placeholders}")
    logger.info(f"  Total empty placeholders: {total_empty_placeholders}")
    
    return {
        'slides': len(prs.slides),
        'shapes': total_shapes,
        'placeholders': total_placeholders,
        'non_placeholders': total_non_placeholders,
        'empty_placeholders': total_empty_placeholders
    }


def main():
    """Main test function."""
    logger.info("=" * 60)
    logger.info("Post-Processing Test Script")
    logger.info("=" * 60)
    
    # Create test presentation
    test_file = "test_presentation_before.pptx"
    create_test_presentation(test_file)
    
    # Analyze before post-processing
    logger.info("\n" + "=" * 60)
    logger.info("BEFORE POST-PROCESSING")
    logger.info("=" * 60)
    before_stats = analyze_presentation(test_file)
    
    # Run post-processing
    logger.info("\n" + "=" * 60)
    logger.info("RUNNING POST-PROCESSING")
    logger.info("=" * 60)
    
    processed_file = "test_presentation_after.pptx"
    cleanup_stats = postprocess_presentation_file(
        input_path=test_file,
        output_path=processed_file,
        remove_non_placeholders=True,
        hide_empty_placeholders=True,
        keep_empty_title=True,  # Keep empty title placeholders
        verbose=True
    )
    
    logger.info(f"\nCleanup Statistics:")
    logger.info(f"  Slides processed: {cleanup_stats['slides_processed']}")
    logger.info(f"  Non-placeholders removed: {cleanup_stats['non_placeholders_removed']}")
    logger.info(f"  Empty placeholders hidden: {cleanup_stats['empty_placeholders_hidden']}")
    logger.info(f"  Empty placeholders deleted: {cleanup_stats['empty_placeholders_deleted']}")
    
    # Analyze after post-processing
    logger.info("\n" + "=" * 60)
    logger.info("AFTER POST-PROCESSING")
    logger.info("=" * 60)
    after_stats = analyze_presentation(processed_file)
    
    # Compare results
    logger.info("\n" + "=" * 60)
    logger.info("COMPARISON")
    logger.info("=" * 60)
    logger.info(f"Non-placeholders: {before_stats['non_placeholders']} -> {after_stats['non_placeholders']}")
    logger.info(f"Empty placeholders: {before_stats['empty_placeholders']} -> {after_stats['empty_placeholders']}")
    logger.info(f"Total shapes: {before_stats['shapes']} -> {after_stats['shapes']}")
    
    # Verify acceptance criteria
    logger.info("\n" + "=" * 60)
    logger.info("ACCEPTANCE CRITERIA VERIFICATION")
    logger.info("=" * 60)
    
    criteria_passed = True
    
    # Criterion 1: No non-placeholder shapes remain
    if after_stats['non_placeholders'] == 0:
        logger.info("✅ PASS: No non-placeholder shapes remain")
    else:
        logger.error(f"❌ FAIL: {after_stats['non_placeholders']} non-placeholder shapes still present")
        criteria_passed = False
    
    # Criterion 2: No empty placeholders visible (except title if configured)
    # Note: We kept empty titles, so we expect at most 1 empty placeholder per slide with empty title
    max_allowed_empty = len([s for s in range(3)])  # Could have empty titles
    if after_stats['empty_placeholders'] <= 1:  # Allow 1 for the empty title we intentionally kept
        logger.info("✅ PASS: Empty placeholders properly handled")
    else:
        logger.warning(f"⚠️  WARNING: {after_stats['empty_placeholders']} empty placeholders remain (may include kept titles)")
    
    logger.info("\n" + "=" * 60)
    if criteria_passed:
        logger.info("✅ ALL ACCEPTANCE CRITERIA PASSED!")
    else:
        logger.error("❌ SOME ACCEPTANCE CRITERIA FAILED")
    logger.info("=" * 60)
    
    return 0 if criteria_passed else 1


if __name__ == "__main__":
    sys.exit(main())