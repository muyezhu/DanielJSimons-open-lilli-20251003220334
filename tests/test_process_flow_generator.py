"""Tests for the Mermaid process flow generator (T-52)."""

from pathlib import Path
from unittest.mock import patch

import pytest

from open_lilli.models import ProcessFlowConfig, ProcessFlowStep, ProcessFlowType
from open_lilli.process_flow_generator import ProcessFlowGenerator


@pytest.fixture
def sample_flow_config() -> ProcessFlowConfig:
    """Return a simple sequential process flow configuration."""
    return ProcessFlowConfig(
        flow_type=ProcessFlowType.SEQUENTIAL,
        title="Sample Flow",
        steps=[
            ProcessFlowStep(id="start", label="Start", step_type="start", connections=["step2"]),
            ProcessFlowStep(id="step2", label="Process", step_type="process", connections=["end"]),
            ProcessFlowStep(id="end", label="Finish", step_type="end", connections=[]),
        ],
        orientation="horizontal",
        use_template_colors=False,
        show_step_numbers=True,
    )


def test_generate_mermaid_code_contains_connections(sample_flow_config: ProcessFlowConfig) -> None:
    """The generated Mermaid code should include node connections."""
    generator = ProcessFlowGenerator()
    mermaid_code = generator._generate_mermaid_code(sample_flow_config)

    assert mermaid_code.startswith("flowchart")
    assert "start --> step2" in mermaid_code
    assert "step2 --> end" in mermaid_code


def test_generate_process_flow_fallback_creates_svg(tmp_path: Path, sample_flow_config: ProcessFlowConfig) -> None:
    """When Mermaid CLI is unavailable, a fallback SVG should still be produced."""
    with patch.object(ProcessFlowGenerator, "_check_mermaid_availability", return_value=False):
        generator = ProcessFlowGenerator()

    output_path = tmp_path / "flow.svg"
    svg_path = generator.generate_process_flow(sample_flow_config, output_path)

    assert svg_path is not None
    assert svg_path.exists()
    svg_content = svg_path.read_text(encoding="utf-8")
    assert "<svg" in svg_content


def test_recolor_svg_with_template_replaces_colors(tmp_path: Path) -> None:
    """Template colors should replace default SVG colors."""
    svg_path = tmp_path / "diagram.svg"
    svg_path.write_text('<svg><rect fill="#1f77b4" stroke="#000000" /></svg>', encoding="utf-8")

    class DummyTemplateParser:
        def __init__(self) -> None:
            self.palette = {
                "dk1": "#123456",
                "lt1": "#fafafa",
                "acc1": "#112233",
                "acc2": "#334455",
                "acc3": "#556677",
            }

    with patch.object(ProcessFlowGenerator, "_check_mermaid_availability", return_value=False):
        generator = ProcessFlowGenerator(template_parser=DummyTemplateParser())

    generator._recolor_svg_with_template(svg_path)
    content = svg_path.read_text(encoding="utf-8")
    assert "#123456" in content  # Primary color replacement
    assert "#1f77b4" not in content  # Original default should be replaced


def test_create_from_text_description_parses_steps() -> None:
    """Free-form text descriptions should produce sequential steps."""
    description = """
    1. Kick off project
    2. Review requirements
    3. Finalize deliverables
    """

    generator = ProcessFlowGenerator()
    config = generator.create_from_text_description(description, title="Project Flow")

    assert config is not None
    assert config.title == "Project Flow"
    assert len(config.steps) == 3
    assert config.steps[0].step_type == "start"
    assert config.steps[-1].step_type == "end"


def test_validate_flow_config_flags_missing_end(sample_flow_config: ProcessFlowConfig) -> None:
    """Validation should flag flows without an end step."""
    invalid_flow = sample_flow_config.model_copy()
    invalid_flow.steps = [
        ProcessFlowStep(id="start", label="Start", step_type="start", connections=["step2"]),
        ProcessFlowStep(id="step2", label="Process", step_type="process", connections=[]),
    ]

    generator = ProcessFlowGenerator()
    issues = generator.validate_flow_config(invalid_flow)

    assert any("end step" in issue for issue in issues)
