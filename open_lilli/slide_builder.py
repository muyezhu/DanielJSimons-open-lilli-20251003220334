"""Utilities for preparing slide content before assembly."""

from __future__ import annotations

import logging
from math import ceil
from typing import Iterable, List, Optional, Sequence

from .models import BulletItem, SlidePlan

try:  # Optional import – builder can operate without template insights
    from .template_parser import TemplateParser
except ImportError:  # pragma: no cover - defensive, should not happen in tests
    TemplateParser = None  # type: ignore

logger = logging.getLogger(__name__)


class SlideBuilder:
    """Detects content overflow and prepares slide plans for assembly.

    The builder performs lightweight heuristics before the :class:`SlideAssembler`
    lays content into the PowerPoint template.  In particular, we estimate the
    number of text lines that a slide would require and proactively split
    overflowing bullet lists so that slides remain readable.
    """

    def __init__(
        self,
        template_parser: Optional["TemplateParser"] = None,
        *,
        max_lines_per_slide: int = 12,
        avg_chars_per_line: int = 45,
        indentation_penalty: float = 0.15,
        overflow_layout: Optional[str] = "two_column",
    ) -> None:
        """Create a :class:`SlideBuilder`.

        Args:
            template_parser: Optional template parser for layout lookups.
            max_lines_per_slide: Maximum estimated text lines allowed per slide.
            avg_chars_per_line: Characters we assume comfortably fit on one line.
            indentation_penalty: Fractional penalty applied per indent level to
                account for narrower text boxes for sub-bullets.
            overflow_layout: Semantic layout name used when creating an
                additional slide due to overflow.  ``None`` keeps the original
                layout for all parts.
        """

        if max_lines_per_slide <= 0:
            raise ValueError("max_lines_per_slide must be positive")
        if avg_chars_per_line <= 0:
            raise ValueError("avg_chars_per_line must be positive")
        if not 0 <= indentation_penalty < 1:
            raise ValueError("indentation_penalty must be between 0 and 1")

        self.template_parser = template_parser
        self.max_lines_per_slide = max_lines_per_slide
        self.avg_chars_per_line = avg_chars_per_line
        self.indentation_penalty = indentation_penalty
        self.overflow_layout = overflow_layout

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def build(self, slides: Sequence[SlidePlan]) -> List[SlidePlan]:
        """Return slide plans with text overflow mitigations applied."""

        prepared: List[SlidePlan] = []
        for slide in slides:
            prepared.extend(self._prepare_slide(slide))

        # Re-index the slides so that downstream assemblers can rely on order
        for idx, slide in enumerate(prepared):
            slide.index = idx

        return prepared

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _prepare_slide(self, slide: SlidePlan) -> List[SlidePlan]:
        if not slide.get_effective_bullets():
            return [slide]

        line_estimate = self._estimate_total_lines(slide)
        logger.debug(
            "Estimated %s lines for slide %s (threshold=%s)",
            line_estimate,
            slide.title,
            self.max_lines_per_slide,
        )

        if line_estimate <= self.max_lines_per_slide:
            return [slide]

        logger.info(
            "Slide '%s' exceeds line threshold (%s > %s); splitting",
            slide.title,
            line_estimate,
            self.max_lines_per_slide,
        )
        return self._split_slide(slide)

    def _estimate_total_lines(self, slide: SlidePlan) -> int:
        bullets = slide.get_effective_bullets()
        return sum(self._estimate_lines_for_bullet(bullet) for bullet in bullets)

    def _estimate_lines_for_bullet(self, bullet: BulletItem) -> int:
        text = bullet.text.strip() if bullet.text else ""
        # Ensure at least one line per bullet even if empty
        if not text:
            return 1

        indent_factor = 1 - min(bullet.level, 5) * self.indentation_penalty
        indent_factor = max(indent_factor, 0.3)  # Prevent extreme shrinkage
        effective_chars = max(10, int(self.avg_chars_per_line * indent_factor))
        return max(1, ceil(len(text) / effective_chars))

    def _split_slide(self, slide: SlidePlan) -> List[SlidePlan]:
        bullets = slide.get_effective_bullets()

        chunks: List[List[BulletItem]] = []
        current_chunk: List[BulletItem] = []
        current_lines = 0

        for bullet in bullets:
            bullet_lines = self._estimate_lines_for_bullet(bullet)

            if current_chunk and current_lines + bullet_lines > self.max_lines_per_slide:
                chunks.append(current_chunk)
                current_chunk = []
                current_lines = 0

            current_chunk.append(bullet)
            current_lines += bullet_lines

        if current_chunk:
            chunks.append(current_chunk)

        if len(chunks) == 1:
            # Overflow caused by a single very dense bullet – fall back to layout.
            cloned_slide = slide.model_copy(deep=True)
            self._apply_overflow_layout(cloned_slide, enforce=True)
            return [cloned_slide]

        prepared_slides: List[SlidePlan] = []
        total_parts = len(chunks)
        fallback_layout_id = self._resolve_overflow_layout_id()

        for part_idx, chunk in enumerate(chunks, start=1):
            new_slide = slide.model_copy(deep=True)
            self._apply_chunk(new_slide, chunk)
            self._update_title_for_part(new_slide, slide.title, part_idx, total_parts)
            self._update_notes_for_part(new_slide, slide.title, part_idx, total_parts)

            if part_idx > 1 and fallback_layout_id is not None:
                new_slide.layout_id = fallback_layout_id
                if self.overflow_layout:
                    new_slide.slide_type = self.overflow_layout
            else:
                new_slide.layout_id = slide.layout_id

            prepared_slides.append(new_slide)

        return prepared_slides

    def _apply_chunk(self, slide: SlidePlan, chunk: Iterable[BulletItem]) -> None:
        # Preserve BulletItem objects when hierarchical data is available
        if slide.bullet_hierarchy is not None:
            slide.bullet_hierarchy = [
                BulletItem(text=item.text, level=item.level)
                for item in chunk
            ]
            slide.bullets = []
        else:
            slide.bullets = [item.text for item in chunk]
            slide.bullet_hierarchy = None

        slide.needs_splitting = False

    def _update_title_for_part(self, slide: SlidePlan, base_title: str, part_idx: int, total_parts: int) -> None:
        if total_parts <= 1:
            return
        slide.title = f"{base_title} (Part {part_idx})"

    def _update_notes_for_part(self, slide: SlidePlan, base_title: str, part_idx: int, total_parts: int) -> None:
        if total_parts <= 1:
            return
        if part_idx < total_parts:
            slide.speaker_notes = f"Part {part_idx} of {base_title} - continue to next slide"
        else:
            slide.speaker_notes = f"Final part of {base_title}"

    def _resolve_overflow_layout_id(self) -> Optional[int]:
        if not self.template_parser or not self.overflow_layout:
            return None

        try:
            return self.template_parser.get_layout_index(self.overflow_layout)
        except Exception as exc:  # pragma: no cover - defensive logging
            logger.debug("Unable to resolve overflow layout '%s': %s", self.overflow_layout, exc)
            return None

    def _apply_overflow_layout(self, slide: SlidePlan, *, enforce: bool = False) -> None:
        if not self.overflow_layout:
            return

        layout_id = self._resolve_overflow_layout_id()
        if layout_id is not None:
            slide.layout_id = layout_id
            slide.slide_type = self.overflow_layout
        elif enforce:
            # Ensure we still flag the slide as the overflow layout type even when
            # the template parser cannot resolve the ID – this informs downstream
            # components that the layout should change if possible.
            slide.slide_type = self.overflow_layout

