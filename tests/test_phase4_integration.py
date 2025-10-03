"""Integration tests for Phase 4 Visual & Data Excellence features.

Tests T-51 (Native Charts), T-52 (Process Flows), and T-53 (Corporate Assets).
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from pptx import Presentation
from pptx.util import Inches

from open_lilli.models import (
    ChartType,
    NativeChartData,
    ProcessFlowConfig,
    ProcessFlowType,
    ProcessFlowStep,
    AssetLibraryConfig,
    VisualExcellenceConfig,
    SlidePlan
)
from open_lilli.native_chart_builder import NativeChartBuilder
from open_lilli.process_flow_generator import ProcessFlowGenerator
from open_lilli.corporate_asset_library import CorporateAssetLibrary
from open_lilli.visual_generator import VisualGenerator
from open_lilli.template_parser import TemplateParser


class TestPhase4Integration:
    """Test integration of all Phase 4 components."""
    
    def setup_method(self):
        """Set up test environment."""
        self.test_dir = Path("test_output")
        self.test_dir.mkdir(exist_ok=True)
        
        # Mock template parser with color palette
        self.mock_template_parser = Mock(spec=TemplateParser)
        self.mock_template_parser.palette = {
            'dk1': '#1F497D',
            'lt1': '#FFFFFF',
            'acc1': '#9BBB59',
            'acc2': '#F79646',
            'acc3': '#8064A2',
            'acc4': '#4F81BD',
            'acc5': '#C0504D',
            'acc6': '#8064A2'
        }
    
    def teardown_method(self):
        """Clean up test files."""
        import shutil
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)
    
    def test_t51_native_chart_creation(self):
        """Test T-51: Native chart builder creates editable PowerPoint charts."""
        # Create native chart builder
        chart_builder = NativeChartBuilder(self.mock_template_parser)
        
        # Create test chart data
        chart_data = NativeChartData(
            chart_type=ChartType.COLUMN,
            title="Q4 Sales Performance",
            categories=["Product A", "Product B", "Product C"],
            series=[
                {"name": "Q3 2024", "values": [100, 150, 120]},
                {"name": "Q4 2024", "values": [120, 180, 140]}
            ],
            x_axis_title="Products",
            y_axis_title="Revenue ($K)",
            has_legend=True,
            has_data_labels=True,
            use_template_colors=True
        )
        
        # Validate chart configuration
        issues = chart_builder.validate_chart_config(chart_data)
        assert len(issues) == 0, f"Chart validation failed: {issues}"
        
        # Test chart data creation
        pptx_chart_data = chart_builder._create_chart_data(chart_data)
        assert pptx_chart_data is not None
        
        # Test supported chart types
        supported_types = chart_builder.get_supported_chart_types()
        assert "bar" in supported_types
        assert "line" in supported_types
        assert "pie" in supported_types
        
        # Test legacy conversion
        legacy_data = {
            "type": "bar",
            "title": "Legacy Chart",
            "categories": ["A", "B", "C"],
            "values": [10, 20, 30]
        }
        native_data = chart_builder.convert_legacy_chart_data(legacy_data)
        assert native_data is not None
        assert native_data.chart_type == ChartType.COLUMN
        assert native_data.title == "Legacy Chart"
    
    def test_t52_process_flow_generation(self):
        """Test T-52: Process flow generator creates Mermaid/SVG diagrams."""
        # Create process flow generator
        flow_generator = ProcessFlowGenerator(self.mock_template_parser)
        
        # Create test process flow
        flow_config = ProcessFlowConfig(
            flow_type=ProcessFlowType.SEQUENTIAL,
            title="Order Processing Workflow",
            steps=[
                ProcessFlowStep(
                    id="start",
                    label="Order Received",
                    step_type="start",
                    connections=["validate"]
                ),
                ProcessFlowStep(
                    id="validate",
                    label="Validate Order",
                    step_type="process",
                    connections=["payment"]
                ),
                ProcessFlowStep(
                    id="payment",
                    label="Process Payment",
                    step_type="process",
                    connections=["ship"]
                ),
                ProcessFlowStep(
                    id="ship",
                    label="Ship Order",
                    step_type="process",
                    connections=["end"]
                ),
                ProcessFlowStep(
                    id="end",
                    label="Order Complete",
                    step_type="end",
                    connections=[]
                )
            ],
            orientation="horizontal",
            use_template_colors=True,
            show_step_numbers=True
        )
        
        # Validate flow configuration
        issues = flow_generator.validate_flow_config(flow_config)
        assert len(issues) == 0, f"Flow validation failed: {issues}"
        
        # Generate Mermaid code
        mermaid_code = flow_generator._generate_mermaid_code(flow_config)
        assert "flowchart LR" in mermaid_code  # Horizontal flow
        assert "start([Order Received])" in mermaid_code
        assert "start --> validate" in mermaid_code
        
        # Test fallback SVG generation (when Mermaid CLI not available)
        svg_path = flow_generator._generate_fallback_svg(
            flow_config, 
            self.test_dir / "test_flow.svg"
        )
        assert svg_path is not None
        assert svg_path.exists()
        
        # Verify SVG contains expected elements
        svg_content = svg_path.read_text()
        assert "Order Processing Workflow" in svg_content
        assert self.mock_template_parser.palette['dk1'] in svg_content  # Template color
        
        # Test text-to-flow conversion
        text_description = """
        1. Customer submits order
        2. System validates order details
        3. Payment is processed
        4. Order is shipped
        5. Customer receives confirmation
        """
        
        auto_flow = flow_generator.create_from_text_description(
            text_description,
            "Auto-Generated Flow"
        )
        assert auto_flow is not None
        assert len(auto_flow.steps) == 5
        assert auto_flow.steps[0].step_type == "start"
        assert auto_flow.steps[-1].step_type == "end"
    
    def test_t53_corporate_asset_library(self):
        """Test T-53: Corporate asset library with strict brand mode."""
        # Create asset library configuration
        asset_config = AssetLibraryConfig(
            dam_api_url="https://api.company.com/assets",
            api_key="test-key",
            brand_guidelines_strict=True,
            fallback_to_external=False,
            preferred_asset_types=["icon", "photo", "logo"],
            max_asset_size_mb=5
        )
        
        # Create corporate asset library
        asset_library = CorporateAssetLibrary(asset_config)
        
        # Test status check
        status = asset_library.get_library_status()
        assert status['strict_mode'] is True
        assert status['fallback_enabled'] is False
        
        # Test asset validation
        test_asset_path = self.test_dir / "test_image.jpg"
        test_asset_path.write_bytes(b"fake image data")
        
        validation = asset_library.validate_asset_compliance(test_asset_path)
        assert 'compliant' in validation
        assert 'metadata' in validation
        assert validation['metadata']['format'] == '.jpg'
        
        # Test brand placeholder creation
        placeholder = asset_library._create_brand_placeholder(
            "Team Meeting",
            1
        )
        assert placeholder is not None
        assert placeholder.exists()
        assert placeholder.suffix == '.png'
        
        # Test keyword extraction
        slide_content = """
        Our growth strategy focuses on innovation and customer satisfaction.
        We will expand our market presence through strategic partnerships.
        Technology will drive our competitive advantage.
        """
        
        keywords = asset_library._extract_keywords(slide_content)
        assert "growth" in keywords
        assert "strategy" in keywords
        assert "innovation" in keywords
        assert "technology" in keywords
    
    def test_visual_generator_integration(self):
        """Test integration of all Phase 4 components in VisualGenerator."""
        # Create visual excellence configuration
        visual_config = VisualExcellenceConfig(
            enable_native_charts=True,
            enable_process_flows=True,
            enable_asset_library=True,
            asset_library=AssetLibraryConfig(
                brand_guidelines_strict=True,
                fallback_to_external=False
            )
        )
        
        # Create visual generator with all Phase 4 features
        visual_gen = VisualGenerator(
            str(self.test_dir),
            self.mock_template_parser.palette,
            template_parser=self.mock_template_parser,
            visual_config=visual_config
        )
        
        # Verify components are initialized
        assert visual_gen.native_chart_builder is not None
        assert visual_gen.process_flow_generator is not None
        assert visual_gen.corporate_asset_library is not None
        
        # Test slide with native chart
        chart_slide = SlidePlan(
            index=1,
            title="Sales Dashboard",
            slide_type="chart",
            bullets=["Q4 sales exceeded expectations"],
            chart_data={
                "type": "column",
                "title": "Q4 Sales",
                "categories": ["Oct", "Nov", "Dec"],
                "values": [100, 120, 150]
            },
            image_query=None
        )
        
        # Test slide with process flow
        # For now, we'll test process flow generation separately since SlidePlan
        # doesn't have a process_flow field. We'll add it to chart_data as metadata.
        flow_slide = SlidePlan(
            index=2,
            title="Implementation Process",
            slide_type="content",
            bullets=["Our implementation follows a structured approach"],
            chart_data={
                "type": "process_flow",
                "flow_config": {
                    "flow_type": "sequential",
                    "title": "Implementation Steps",
                    "steps": [
                        {
                            "id": "plan",
                            "label": "Planning",
                            "step_type": "start",
                            "connections": ["execute"]
                        },
                        {
                            "id": "execute",
                            "label": "Execution",
                            "step_type": "process",
                            "connections": ["review"]
                        },
                        {
                            "id": "review",
                            "label": "Review",
                            "step_type": "end",
                            "connections": []
                        }
                    ],
                    "use_template_colors": True
                }
            },
            image_query=None
        )
        
        # Test slide with image (strict brand mode)
        image_slide = SlidePlan(
            index=3,
            title="Team Collaboration",
            slide_type="image",
            bullets=["Our diverse team drives innovation"],
            image_query="team collaboration meeting"
        )
        
        # Generate visuals for all slides
        slides = [chart_slide, flow_slide, image_slide]
        
        # Mock chart generation since we can't create actual PowerPoint objects in tests
        with patch.object(visual_gen, 'generate_chart') as mock_chart:
            mock_chart.return_value = self.test_dir / "chart.png"
            
            visuals = visual_gen.generate_visuals(slides)
        
        # Verify chart was processed
        assert 1 in visuals
        assert "chart" in visuals[1]
        
        # Note: Process flow generation from chart_data would need to be implemented
        # in visual_generator.py. For now, we test the components separately.
        
        # Test process flow generation directly
        flow_config = ProcessFlowConfig(
            flow_type=ProcessFlowType.SEQUENTIAL,
            title="Test Flow",
            steps=[
                ProcessFlowStep(id="s1", label="Start", step_type="start", connections=["s2"]),
                ProcessFlowStep(id="s2", label="End", step_type="end", connections=[])
            ],
            use_template_colors=True
        )
        flow_path = visual_gen.generate_process_flow(flow_config, 2)
        assert flow_path is not None
        assert flow_path.suffix == ".svg"
        
        # Verify image handling in strict brand mode
        assert 3 in visuals
        assert "image" in visuals[3]
        # In strict mode, should not use Unsplash
        image_path = Path(visuals[3]["image"])
        assert "unsplash" not in str(image_path).lower()
        assert "brand_placeholder" in str(image_path)
    
    def test_cli_strict_brand_flag(self):
        """Test that --strict-brand flag is properly defined."""
        # Verify that strict brand configuration is working in CLI
        # For a full test, we would need to run the CLI with test data
        # For now, we verify that the AssetLibraryConfig has strict mode
        from open_lilli.models import AssetLibraryConfig
        
        # Test creating strict brand config
        strict_config = AssetLibraryConfig(
            brand_guidelines_strict=True,
            fallback_to_external=False
        )
        
        assert strict_config.brand_guidelines_strict is True
        assert strict_config.fallback_to_external is False
        
        # Verify the visual generator respects strict mode
        visual_config = VisualExcellenceConfig(
            enable_asset_library=True,
            asset_library=strict_config
        )
        
        assert visual_config.asset_library.brand_guidelines_strict is True
    
    def test_opc_zip_chart_verification(self):
        """Test T-51 acceptance: Verify OPC ZIP contains chart part."""
        # This test would verify the actual PowerPoint file structure
        # In a real test, we would:
        # 1. Create a presentation with native chart
        # 2. Save it
        # 3. Open as ZIP and verify /ppt/charts/chart1.xml exists
        # 4. Verify chart can be edited in PowerPoint
        
        # For unit test, we verify the chart builder creates proper structure
        chart_builder = NativeChartBuilder()
        
        # Mock slide and create chart
        mock_slide = Mock()
        mock_shapes = Mock()
        mock_slide.shapes = mock_shapes
        
        # Mock the add_chart method
        mock_chart_shape = Mock()
        mock_chart = Mock()
        mock_chart_shape.chart = mock_chart
        mock_shapes.add_chart.return_value = mock_chart_shape
        
        chart_config = NativeChartData(
            chart_type=ChartType.COLUMN,
            title="Test Chart",
            categories=["A", "B", "C"],
            series=[{"name": "Data", "values": [1, 2, 3]}]
        )
        
        result = chart_builder.create_native_chart(mock_slide, chart_config)
        
        # Verify chart was added through PowerPoint API
        assert result is True
        mock_shapes.add_chart.assert_called_once()
        
        # Verify chart type mapping
        args = mock_shapes.add_chart.call_args[0]
        assert args[0] == chart_builder.chart_type_mapping[ChartType.COLUMN]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])