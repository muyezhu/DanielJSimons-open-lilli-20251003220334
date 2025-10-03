"""Utilities for cleaning up slides after assembly."""

from __future__ import annotations

import logging
from typing import Iterable, Optional, Sequence, Set

from pptx.enum.shapes import MSO_SHAPE_TYPE, PP_PLACEHOLDER
from pptx.presentation import Presentation

logger = logging.getLogger(__name__)

# Shape types that should be preserved even though they are not placeholders.
DEFAULT_SHAPE_TYPE_WHITELIST: Set[int] = {
    MSO_SHAPE_TYPE.PICTURE,
    MSO_SHAPE_TYPE.CHART,
    MSO_SHAPE_TYPE.DIAGRAM,
    MSO_SHAPE_TYPE.TABLE,
    MSO_SHAPE_TYPE.GROUP,
    MSO_SHAPE_TYPE.MEDIA,
}


def _remove_shape(shape) -> bool:
    """Remove a shape from the slide tree if possible."""
    try:
        element = getattr(shape, "element", None)
        parent = element.getparent() if element is not None else None
        if parent is not None:
            parent.remove(element)
            return True
    except Exception as exc:  # pragma: no cover - fallback path
        logger.debug("Failed to remove shape directly: %s", exc)
    # If removal failed, try hiding the shape to keep it from rendering.
    if hasattr(shape, "visible"):
        try:
            shape.visible = False
            return False
        except Exception as exc:  # pragma: no cover - defensive
            logger.debug("Failed to hide shape: %s", exc)
    return False


def _shape_has_picture(shape) -> bool:
    if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
        try:
            image = getattr(shape, "image", None)
            return image is not None
        except Exception:
            return False
    return False


def _placeholder_has_text(placeholder) -> bool:
    text_frame = getattr(placeholder, "text_frame", None)
    if text_frame is not None:
        text = getattr(text_frame, "text", "")
        if text and text.strip():
            return True
        # Some placeholders may store text in paragraphs without aggregating in ``text``
        paragraphs = getattr(text_frame, "paragraphs", None)
        if paragraphs:
            for paragraph in paragraphs:
                runs = getattr(paragraph, "runs", None)
                if runs:
                    for run in runs:
                        run_text = getattr(run, "text", "")
                        if run_text and run_text.strip():
                            return True
    text_attr = getattr(placeholder, "text", None)
    if text_attr and str(text_attr).strip():
        return True
    return False


def _placeholder_has_image(placeholder) -> bool:
    placeholder_type = getattr(getattr(placeholder, "placeholder_format", None), "type", None)
    if placeholder_type == PP_PLACEHOLDER.PICTURE:
        try:
            image = getattr(placeholder, "image", None)
            return image is not None
        except Exception:
            return False
    # Some layouts return content placeholders that accept images via ``insert_picture``.
    if placeholder.shape_type == MSO_SHAPE_TYPE.PICTURE:
        return _shape_has_picture(placeholder)
    return False


def _is_placeholder_empty(placeholder) -> bool:
    has_text = _placeholder_has_text(placeholder)
    if has_text:
        return False
    if _placeholder_has_image(placeholder):
        return False
    # If no text and no supported content (image), treat as empty
    return True


def _is_shape_whitelisted(shape, shape_type_whitelist: Optional[Iterable[int]], shape_name_whitelist: Optional[Sequence[str]]) -> bool:
    if shape_type_whitelist and shape.shape_type in shape_type_whitelist:
        return True
    if shape_name_whitelist and getattr(shape, "name", None) in shape_name_whitelist:
        return True
    # Automatically keep picture shapes that successfully host an image
    if shape.shape_type == MSO_SHAPE_TYPE.PICTURE and _shape_has_picture(shape):
        return True
    return False


def clean_slide(
    slide,
    shape_type_whitelist: Optional[Iterable[int]] = None,
    shape_name_whitelist: Optional[Sequence[str]] = None,
) -> None:
    """Clean a single slide by removing unwanted shapes and empty placeholders."""

    if shape_type_whitelist is None:
        shape_type_whitelist = DEFAULT_SHAPE_TYPE_WHITELIST

    shapes_to_remove = []
    placeholders_to_remove = []

    for shape in list(slide.shapes):
        is_placeholder = getattr(shape, "is_placeholder", False)
        if not is_placeholder:
            if not _is_shape_whitelisted(shape, shape_type_whitelist, shape_name_whitelist):
                logger.debug("Removing non-placeholder shape '%s' (type=%s)", getattr(shape, "name", ""), shape.shape_type)
                shapes_to_remove.append(shape)
        else:
            if _is_placeholder_empty(shape):
                logger.debug(
                    "Removing empty placeholder '%s' (type=%s)",
                    getattr(shape, "name", ""),
                    getattr(getattr(shape, "placeholder_format", None), "type", None),
                )
                placeholders_to_remove.append(shape)

    for shape in shapes_to_remove:
        _remove_shape(shape)
    for placeholder in placeholders_to_remove:
        _remove_shape(placeholder)


def postprocess_presentation(
    presentation: Presentation,
    shape_type_whitelist: Optional[Iterable[int]] = None,
    shape_name_whitelist: Optional[Sequence[str]] = None,
) -> None:
    """Run clean-up routines on an entire presentation."""

    for slide in presentation.slides:
        clean_slide(slide, shape_type_whitelist=shape_type_whitelist, shape_name_whitelist=shape_name_whitelist)
