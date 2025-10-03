"""Open Lilli - AI-powered PowerPoint generation tool."""

__version__ = "0.1.0"

from .chart_advisor import ChartAdvisor
from .visual_proofreader import (
    VisualProofreader,
    DesignIssue,
    DesignIssueType,
    ProofreadingResult,
)
from .flow_intelligence import (
    FlowIntelligence,
    TransitionSuggestion,
    TransitionType,
    FlowAnalysisResult,
)
from .engagement_tuner import (
    EngagementPromptTuner,
    EngagementMetrics,
    VerbAnalysis,
)
from .template_compatibility import TemplateCompatibilityChecker
from .template_intelligence import TemplateIntelligenceEngine

__all__ = [
    "ChartAdvisor",
    "VisualProofreader",
    "DesignIssue",
    "DesignIssueType",
    "ProofreadingResult",
    "FlowIntelligence",
    "TransitionSuggestion",
    "TransitionType",
    "FlowAnalysisResult",
    "EngagementPromptTuner",
    "EngagementMetrics",
    "VerbAnalysis",
    "TemplateCompatibilityChecker",
    "TemplateIntelligenceEngine",
]
