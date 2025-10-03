#!/usr/bin/env python3
"""
Demo script for WCAG accessibility features in Open Lilli.

This script demonstrates:
1. Alt-text auto-generation for images
2. WCAG contrast ratio checking
3. Reading order validation
4. Automatic accessibility improvements
"""

import logging
import sys
from pathlib import Path
import tempfile

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

from open_lilli.accessibility_checker import AccessibilityChecker, WCAGLevel, ContrastRatio
from open_lilli.slide_assembler import SlideAssembler
from open_lilli.template_parser import TemplateParser
from open_lilli.models import Outline, SlidePlan

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_sample_presentation_with_issues():
    """Create a sample presentation with accessibility issues for testing."""
    logger.info("Creating sample presentation with accessibility issues...")
    
    prs = Presentation()
    
    # Slide 1: Title slide with good contrast
    slide1 = prs.slides.add_slide(prs.slide_layouts[0])
    slide1.shapes.title.text = "Accessibility Demo"
    subtitle = slide1.placeholders[1] if len(slide1.placeholders) > 1 else None
    if subtitle:
        subtitle.text = "Demonstrating WCAG Compliance Features"
    
    # Slide 2: Content with poor contrast
    slide2 = prs.slides.add_slide(prs.slide_layouts[1])
    slide2.shapes.title.text = "Poor Contrast Example"
    
    content = slide2.placeholders[1] if len(slide2.placeholders) > 1 else None
    if content:
        tf = content.text_frame
        tf.text = "This text has poor contrast"
        
        # Set light gray text (poor contrast on white background)
        for paragraph in tf.paragraphs:
            for run in paragraph.runs:
                run.font.color.rgb = RGBColor(200, 200, 200)  # Light gray
                run.font.size = Pt(14)
    
    # Slide 3: Multiple text boxes (reading order test)
    slide3 = prs.slides.add_slide(prs.slide_layouts[5])  # Blank layout
    slide3.shapes.title.text = "Reading Order Test"
    
    # Add text boxes in non-logical order
    textbox1 = slide3.shapes.add_textbox(
        left=Inches(1), top=Inches(2), width=Inches(3), height=Inches(1)
    )
    textbox1.text_frame.text = "Step 1: First item (top-left)"
    
    textbox3 = slide3.shapes.add_textbox(
        left=Inches(5), top=Inches(2), width=Inches(3), height=Inches(1)
    )
    textbox3.text_frame.text = "Step 3: Third item (top-right)"
    
    textbox2 = slide3.shapes.add_textbox(
        left=Inches(1), top=Inches(4), width=Inches(3), height=Inches(1)
    )
    textbox2.text_frame.text = "Step 2: Second item (bottom-left)"
    
    # Slide 4: Image without alt-text
    slide4 = prs.slides.add_slide(prs.slide_layouts[5])
    slide4.shapes.title.text = "Image Accessibility"
    
    # Create a dummy image file
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        # Create a simple image (would normally be a real image)
        from PIL import Image, ImageDraw, ImageFont
        
        img = Image.new('RGB', (400, 300), color='white')
        draw = ImageDraw.Draw(img)
        
        # Draw a simple chart
        draw.rectangle([50, 50, 350, 250], outline='black', width=2)
        draw.rectangle([100, 150, 150, 250], fill='blue')
        draw.rectangle([175, 100, 225, 250], fill='green')
        draw.rectangle([250, 125, 300, 250], fill='red')
        draw.text((150, 20), "Sales Chart", fill='black')
        
        img.save(tmp.name)
        img_path = tmp.name
    
    # Add image without alt-text
    picture = slide4.shapes.add_picture(
        img_path, 
        left=Inches(2), 
        top=Inches(2.5), 
        width=Inches(5), 
        height=Inches(3.75)
    )
    
    return prs, Path(img_path)


def demonstrate_contrast_checking():
    """Demonstrate contrast ratio calculations and WCAG compliance checking."""
    print("\n" + "="*60)
    print("CONTRAST RATIO DEMONSTRATION")
    print("="*60)
    
    test_cases = [
        {
            "name": "Black on White",
            "text": (0, 0, 0),
            "bg": (255, 255, 255),
            "font_size": 12,
            "is_bold": False
        },
        {
            "name": "Light Gray on White",
            "text": (200, 200, 200),
            "bg": (255, 255, 255),
            "font_size": 12,
            "is_bold": False
        },
        {
            "name": "Medium Gray on White (Large Text)",
            "text": (150, 150, 150),
            "bg": (255, 255, 255),
            "font_size": 18,
            "is_bold": False
        },
        {
            "name": "Blue on Light Blue",
            "text": (0, 0, 255),
            "bg": (200, 200, 255),
            "font_size": 14,
            "is_bold": True
        },
        {
            "name": "White on Dark Gray",
            "text": (255, 255, 255),
            "bg": (50, 50, 50),
            "font_size": 12,
            "is_bold": False
        }
    ]
    
    for case in test_cases:
        ratio = ContrastRatio.calculate_contrast_ratio(case["text"], case["bg"])
        meets_aa = ContrastRatio.meets_wcag_aa(ratio, case["font_size"], case["is_bold"])
        meets_aaa = ContrastRatio.meets_wcag_aaa(ratio, case["font_size"], case["is_bold"])
        
        print(f"\n{case['name']}:")
        print(f"  Text RGB: {case['text']}")
        print(f"  Background RGB: {case['bg']}")
        print(f"  Font: {case['font_size']}pt {'(bold)' if case['is_bold'] else ''}")
        print(f"  Contrast Ratio: {ratio:.2f}:1")
        print(f"  WCAG AA: {'✓ PASS' if meets_aa else '✗ FAIL'}")
        print(f"  WCAG AAA: {'✓ PASS' if meets_aaa else '✗ FAIL'}")
        
        if not meets_aa:
            # Calculate required ratio
            is_large = (case["font_size"] >= 18) or (case["font_size"] >= 14 and case["is_bold"])
            required_aa = 3.0 if is_large else 4.5
            print(f"  Required for AA: {required_aa}:1")


def demonstrate_accessibility_checking():
    """Demonstrate comprehensive accessibility checking."""
    print("\n" + "="*60)
    print("ACCESSIBILITY CHECKING DEMONSTRATION")
    print("="*60)
    
    # Create sample presentation
    prs, img_path = create_sample_presentation_with_issues()
    
    # Save presentation
    with tempfile.NamedTemporaryFile(suffix=".pptx", delete=False) as tmp:
        prs.save(tmp.name)
        pptx_path = Path(tmp.name)
    
    try:
        # Initialize accessibility checker
        checker = AccessibilityChecker(wcag_level=WCAGLevel.AA)
        
        print("\n1. Checking original presentation for accessibility issues...")
        print("-" * 40)
        
        # Check presentation
        result = checker.check_presentation(pptx_path)
        
        # Display results
        print(f"Overall Status: {'✓ PASSED' if result.status == 'pass' else '✗ FAILED'}")
        print(f"\nGate Results:")
        for gate, passed in result.gate_results.items():
            status = "✓" if passed else "✗"
            print(f"  {status} {gate.replace('_', ' ').title()}")
        
        print(f"\nMetrics:")
        for metric, value in result.metrics.items():
            if value > 0:
                print(f"  • {metric.replace('_', ' ').title()}: {value}")
        
        if result.violations:
            print(f"\nViolations Found:")
            for violation in result.violations[:5]:
                print(f"  - {violation}")
        
        if result.recommendations:
            print(f"\nRecommendations:")
            for rec in result.recommendations[:3]:
                print(f"  → {rec}")
        
        # Fix accessibility issues
        print("\n2. Applying automatic fixes...")
        print("-" * 40)
        
        # Add alt-text to images
        print("  • Adding alt-text to images...")
        accessible_path = checker.add_alt_text_to_presentation(pptx_path)
        
        # Fix contrast issues
        print("  • Fixing contrast issues...")
        fixed_path = checker.fix_contrast_issues(accessible_path)
        
        # Check fixed presentation
        print("\n3. Checking fixed presentation...")
        print("-" * 40)
        
        fixed_result = checker.check_presentation(fixed_path)
        
        print(f"Overall Status: {'✓ PASSED' if fixed_result.status == 'pass' else '✗ FAILED'}")
        print(f"\nGate Results After Fixes:")
        for gate, passed in fixed_result.gate_results.items():
            status = "✓" if passed else "✗"
            original_status = "✓" if result.gate_results[gate] else "✗"
            improvement = " (improved!)" if not result.gate_results[gate] and passed else ""
            print(f"  {status} {gate.replace('_', ' ').title()} (was {original_status}){improvement}")
        
        print(f"\nRemaining Issues:")
        if fixed_result.metrics.get("images_without_alt_text", 0) > 0:
            print(f"  • Images without alt-text: {fixed_result.metrics['images_without_alt_text']}")
        if fixed_result.metrics.get("contrast_violations", 0) > 0:
            print(f"  • Contrast violations: {fixed_result.metrics['contrast_violations']}")
        if fixed_result.metrics.get("reading_order_issues", 0) > 0:
            print(f"  • Reading order issues: {fixed_result.metrics['reading_order_issues']}")
        
        if all(fixed_result.gate_results.values()):
            print("\n✓ All accessibility issues have been resolved!")
        
        # Clean up
        accessible_path.unlink()
        fixed_path.unlink()
        
    finally:
        pptx_path.unlink()
        img_path.unlink()


def demonstrate_slide_assembler_integration():
    """Demonstrate accessibility features integrated with SlideAssembler."""
    print("\n" + "="*60)
    print("SLIDE ASSEMBLER INTEGRATION DEMONSTRATION")
    print("="*60)
    
    # Create a simple template
    template_prs = Presentation()
    
    with tempfile.NamedTemporaryFile(suffix=".pptx", delete=False) as tmp:
        template_prs.save(tmp.name)
        template_path = tmp.name
    
    try:
        # Initialize components
        template_parser = TemplateParser(template_path)
        
        # Create assembler with accessibility enabled
        from open_lilli.models import StyleValidationConfig
        validation_config = StyleValidationConfig(enabled=False)
        
        assembler = SlideAssembler(
            template_parser=template_parser,
            validation_config=validation_config,
            enable_accessibility=True,
            wcag_level=WCAGLevel.AA
        )
        
        print("\n1. SlideAssembler Configuration:")
        print(f"  • Accessibility Enabled: {assembler.enable_accessibility}")
        print(f"  • WCAG Level: {assembler.accessibility_checker.wcag_level.value if assembler.accessibility_checker else 'N/A'}")
        
        # Create sample content
        outline = Outline(
            title="Accessibility Demo Presentation",
            subtitle="Testing WCAG Compliance",
            slides=[],  # We'll add slides separately
            language="en"
        )
        
        slides = [
            SlidePlan(
                index=0,
                title="Welcome to Accessibility Demo",
                bullets=["WCAG AA Compliance", "Automatic Alt-text", "Contrast Checking"],
                slide_type="title",
                layout_id=0
            ),
            SlidePlan(
                index=1,
                title="Key Features",
                bullets=[
                    "Alt-text generation for all images",
                    "Contrast ratio validation",
                    "Reading order detection",
                    "Automatic fixes for common issues"
                ],
                slide_type="content",
                layout_id=1
            ),
            SlidePlan(
                index=2,
                title="Compliance Results",
                bullets=[
                    "All images have descriptive alt-text",
                    "Text meets WCAG AA contrast requirements",
                    "Logical reading order maintained"
                ],
                slide_type="content",
                layout_id=1
            )
        ]
        
        # Create some dummy visuals
        visuals = {}
        
        # Create a simple image for slide 2
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as img_tmp:
            from PIL import Image, ImageDraw
            
            img = Image.new('RGB', (400, 300), color='white')
            draw = ImageDraw.Draw(img)
            draw.rectangle([50, 50, 350, 250], outline='blue', width=3)
            draw.text((150, 140), "Feature Diagram", fill='black')
            img.save(img_tmp.name)
            
            visuals[1] = {"image": img_tmp.name}
            img_path = Path(img_tmp.name)
        
        print("\n2. Assembling presentation with accessibility features...")
        
        # Assemble presentation
        output_path = Path("accessibility_demo_output.pptx")
        assembled_path = assembler.assemble(
            outline=outline,
            slides=slides,
            visuals=visuals,
            output_path=output_path
        )
        
        print(f"  • Presentation assembled: {assembled_path}")
        
        # Get accessibility report
        report = assembler.get_accessibility_report()
        if report:
            print("\n3. Accessibility Report from Assembler:")
            print(f"  • Overall Status: {'✓ PASSED' if report['passed'] else '✗ FAILED'}")
            
            if report.get('metrics'):
                print("  • Metrics:")
                for metric, value in report['metrics'].items():
                    print(f"    - {metric}: {value}")
        
        # Clean up
        assembled_path.unlink()
        img_path.unlink()
        
    finally:
        Path(template_path).unlink()


def main():
    """Run all accessibility demonstrations."""
    print("=" * 60)
    print("OPEN LILLI ACCESSIBILITY FEATURES DEMO")
    print("Demonstrating WCAG Compliance & Alt-Text Generation")
    print("=" * 60)
    
    try:
        # Run demonstrations
        demonstrate_contrast_checking()
        demonstrate_accessibility_checking()
        demonstrate_slide_assembler_integration()
        
        print("\n" + "=" * 60)
        print("DEMO COMPLETED SUCCESSFULLY")
        print("=" * 60)
        print("\nKey Takeaways:")
        print("• Open Lilli automatically generates alt-text for images")
        print("• Contrast ratios are validated against WCAG AA/AAA standards")
        print("• Reading order issues are detected and reported")
        print("• Accessibility features are seamlessly integrated into the slide assembly process")
        print("• Presentations can be automatically fixed for common accessibility issues")
        
    except Exception as e:
        logger.error(f"Demo failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()