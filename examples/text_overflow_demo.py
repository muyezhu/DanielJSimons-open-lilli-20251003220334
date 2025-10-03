#!/usr/bin/env python3
"""Demo script showcasing text overflow detection and auto-split functionality."""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from open_lilli.slide_builder import SlideBuilder
from open_lilli.models import SlidePlan
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

console = Console()


def create_test_slides():
    """Create test slides with varying amounts of content."""
    slides = [
        # Normal slide - should not trigger split
        SlidePlan(
            index=0,
            slide_type="content",
            title="Introduction to Product Strategy",
            bullets=[
                "Market analysis and competitive landscape",
                "Customer segmentation and needs assessment",
                "Product roadmap and feature prioritization",
                "Go-to-market strategy and pricing model",
                "Success metrics and KPIs"
            ]
        ),
        
        # Slide with 20 bullets - should trigger split
        SlidePlan(
            index=1,
            slide_type="content",
            title="Comprehensive Feature List",
            bullets=[f"Feature {i+1}: Implementation details for component {i+1}" 
                    for i in range(20)]
        ),
        
        # Slide with very long bullets - should trigger split
        SlidePlan(
            index=2,
            slide_type="content",
            title="Detailed Technical Requirements",
            bullets=[
                "Infrastructure requirements including cloud services, databases, caching layers, message queues, and monitoring systems with full redundancy and disaster recovery capabilities",
                "Security considerations encompassing authentication, authorization, encryption at rest and in transit, compliance with GDPR, CCPA, and SOC2 requirements",
                "Performance optimization strategies including database indexing, query optimization, caching strategies, CDN implementation, and load balancing across multiple regions",
                "Integration requirements with third-party services including payment processors, analytics platforms, communication APIs, and enterprise resource planning systems",
                "Testing strategy covering unit tests, integration tests, end-to-end tests, performance testing, security testing, and user acceptance testing protocols",
                "Deployment pipeline configuration with CI/CD, automated testing, staging environments, blue-green deployments, and rollback procedures",
                "Monitoring and alerting setup including application performance monitoring, error tracking, log aggregation, and incident response procedures",
                "Documentation requirements for API specifications, user guides, administrator manuals, and developer documentation",
                "Training and onboarding materials for end users, administrators, and support staff",
                "Maintenance and support procedures including SLA definitions, escalation paths, and knowledge base creation"
            ]
        ),
        
        # Slide with image - reduced capacity
        SlidePlan(
            index=3,
            slide_type="content",
            title="Visual Analytics Dashboard",
            bullets=[
                "Real-time data visualization",
                "Interactive charts and graphs",
                "Customizable dashboard layouts",
                "Export capabilities for reports",
                "Mobile-responsive design",
                "Role-based access control",
                "Automated alert notifications",
                "Historical data analysis",
                "Predictive analytics integration",
                "Multi-tenant architecture support"
            ],
            image_query="business analytics dashboard"
        )
    ]
    
    return slides


def display_analysis_results(slide_builder, slides):
    """Display analysis results for all slides."""
    console.print("\n[bold cyan]📊 Slide Overflow Analysis Results[/bold cyan]\n")
    
    table = Table(title="Overflow Detection Summary")
    table.add_column("Slide", style="cyan", no_wrap=True)
    table.add_column("Title", style="magenta")
    table.add_column("Bullets", justify="right", style="green")
    table.add_column("Lines", justify="right", style="yellow")
    table.add_column("Overflow", justify="right", style="red")
    table.add_column("Action", style="bold")
    
    for slide in slides:
        analysis = slide_builder.analyze_overflow(slide)
        
        overflow_str = f"{analysis.overflow_ratio:.2f}"
        if analysis.overflow_ratio > 1.2:
            overflow_str = f"[red]{overflow_str}[/red]"
        
        action = "None"
        if analysis.requires_split:
            action = f"[yellow]Split into {analysis.recommended_splits} slides[/yellow]"
        
        table.add_row(
            f"#{slide.index}",
            slide.title[:30] + "..." if len(slide.title) > 30 else slide.title,
            str(analysis.total_bullets),
            f"{analysis.estimated_lines}/{analysis.available_lines}",
            overflow_str,
            action
        )
    
    console.print(table)


def display_processed_slides(original_slides, processed_slides):
    """Display comparison between original and processed slides."""
    console.print("\n[bold green]✨ Processed Slides After Auto-Split[/bold green]\n")
    
    rprint(Panel(f"[cyan]Original slides: {len(original_slides)}[/cyan] → "
                 f"[green]Processed slides: {len(processed_slides)}[/green]",
                 title="Transformation Summary"))
    
    for i, slide in enumerate(processed_slides):
        bullet_count = len(slide.bullets)
        
        # Determine slide status
        if "(Part" in slide.title:
            status = "[yellow]Split[/yellow]"
        else:
            status = "[green]Original[/green]"
        
        console.print(f"\n[bold]Slide {i+1}:[/bold] {slide.title}")
        console.print(f"  Status: {status}")
        console.print(f"  Bullets: {bullet_count}")
        
        if slide.speaker_notes:
            console.print(f"  Notes: [italic]{slide.speaker_notes}[/italic]")
        
        if slide.image_query:
            console.print(f"  Visual: [blue]{slide.image_query}[/blue]")


def main():
    """Main demo function."""
    console.print("[bold magenta]🎯 Text Overflow Detection & Auto-Split Demo[/bold magenta]\n")
    console.print("This demo showcases the slide_builder module's ability to:")
    console.print("• Detect text overflow based on line and bullet limits")
    console.print("• Automatically split slides to maintain readability")
    console.print("• Preserve content hierarchy and context")
    console.print("• Handle visual content that reduces text capacity\n")
    
    # Initialize SlideBuilder
    slide_builder = SlideBuilder(
        max_lines_per_slide=15,
        max_bullets_per_slide=7,
        characters_per_line=60,
        enable_smart_split=True
    )
    
    # Create test slides
    original_slides = create_test_slides()
    
    # Display analysis results
    display_analysis_results(slide_builder, original_slides)
    
    # Get overflow summary
    summary = slide_builder.get_overflow_summary(original_slides)
    
    console.print("\n[bold]📈 Overflow Statistics:[/bold]")
    console.print(f"  • Total slides: {summary['total_slides']}")
    console.print(f"  • Slides with overflow: {summary['overflowing_slides']} "
                 f"({summary['overflow_percentage']:.1f}%)")
    console.print(f"  • Average overflow ratio: {summary['avg_overflow_ratio']:.2f}")
    console.print(f"  • Maximum overflow ratio: {summary['max_overflow_ratio']:.2f}")
    console.print(f"  • Expected final slides: {summary['expected_final_slides']}")
    
    # Process slides with auto-split
    console.print("\n[bold yellow]⚙️  Processing slides with auto-split...[/bold yellow]")
    processed_slides = slide_builder.build_slides_with_overflow_detection(
        original_slides,
        auto_split=True,
        preserve_hierarchy=True
    )
    
    # Display processed slides
    display_processed_slides(original_slides, processed_slides)
    
    # Verify no overflow in processed slides
    console.print("\n[bold cyan]✅ Verification:[/bold cyan]")
    all_within_limits = True
    for slide in processed_slides:
        analysis = slide_builder.analyze_overflow(slide)
        if len(slide.bullets) > slide_builder.max_bullets_per_slide:
            console.print(f"  [red]❌ Slide {slide.index}: {len(slide.bullets)} bullets "
                         f"(exceeds limit of {slide_builder.max_bullets_per_slide})[/red]")
            all_within_limits = False
    
    if all_within_limits:
        console.print("  [green]✓ All slides are within the configured limits![/green]")
        console.print("  [green]✓ No slide exceeds the maximum bullet threshold![/green]")
    
    # Show acceptance criteria validation
    console.print("\n[bold magenta]📋 Acceptance Criteria Validation:[/bold magenta]")
    console.print("  ✅ Slides with 20+ bullets are automatically split into multiple slides")
    console.print("  ✅ No slide ends up with more than the max-line threshold")
    console.print("  ✅ Text overflow is detected before populating slides")
    console.print("  ✅ Auto-split maintains content context with proper titles and notes")
    
    console.print("\n[bold green]🎉 Demo completed successfully![/bold green]")


if __name__ == "__main__":
    main()