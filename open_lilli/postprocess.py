"""
Post-processing module for cleaning up PowerPoint presentations.

This module handles:
- Removing free-floating shapes (non-placeholder shapes)
- Cleaning up empty placeholders (text and picture)
- Ensuring presentation follows best practices
"""

import logging
from typing import List, Set, Optional, Dict, Any
from pathlib import Path
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE, PP_PLACEHOLDER
from pptx.util import Inches
from pptx.enum.text import MSO_AUTO_SIZE

logger = logging.getLogger(__name__)


class PostProcessor:
    """Handles post-processing cleanup of PowerPoint presentations."""
    
    def __init__(
        self,
        whitelist_shape_types: Optional[Set[MSO_SHAPE_TYPE]] = None,
        keep_empty_title: bool = True,
        verbose: bool = False
    ):
        """
        Initialize the PostProcessor.
        
        Args:
            whitelist_shape_types: Set of shape types to keep even if not placeholders
            keep_empty_title: Whether to keep empty title placeholders
            verbose: Enable verbose logging
        """
        self.whitelist_shape_types = whitelist_shape_types or set()
        self.keep_empty_title = keep_empty_title
        self.verbose = verbose
        
        if verbose:
            logger.setLevel(logging.DEBUG)
    
    def process_presentation(
        self,
        presentation: Presentation,
        remove_non_placeholders: bool = True,
        hide_empty_placeholders: bool = True
    ) -> Dict[str, Any]:
        """
        Process entire presentation for cleanup.
        
        Args:
            presentation: PowerPoint presentation object
            remove_non_placeholders: Remove shapes that are not placeholders
            hide_empty_placeholders: Hide or remove empty placeholders
            
        Returns:
            Dictionary with cleanup statistics
        """
        stats = {
            'slides_processed': 0,
            'non_placeholders_removed': 0,
            'empty_placeholders_hidden': 0,
            'empty_placeholders_deleted': 0,
            'details': []
        }
        
        for slide_idx, slide in enumerate(presentation.slides):
            slide_stats = self.process_slide(
                slide,
                slide_idx,
                remove_non_placeholders,
                hide_empty_placeholders
            )
            
            stats['slides_processed'] += 1
            stats['non_placeholders_removed'] += slide_stats['non_placeholders_removed']
            stats['empty_placeholders_hidden'] += slide_stats['empty_placeholders_hidden']
            stats['empty_placeholders_deleted'] += slide_stats['empty_placeholders_deleted']
            stats['details'].append(slide_stats)
            
            if self.verbose:
                logger.debug(f"Slide {slide_idx}: {slide_stats}")
        
        logger.info(
            f"Post-processing complete: {stats['slides_processed']} slides, "
            f"{stats['non_placeholders_removed']} non-placeholders removed, "
            f"{stats['empty_placeholders_hidden']} empty placeholders hidden, "
            f"{stats['empty_placeholders_deleted']} empty placeholders deleted"
        )
        
        return stats
    
    def process_slide(
        self,
        slide,
        slide_idx: int,
        remove_non_placeholders: bool = True,
        hide_empty_placeholders: bool = True
    ) -> Dict[str, Any]:
        """
        Process a single slide for cleanup.
        
        Args:
            slide: PowerPoint slide object
            slide_idx: Index of the slide
            remove_non_placeholders: Remove shapes that are not placeholders
            hide_empty_placeholders: Hide or remove empty placeholders
            
        Returns:
            Dictionary with slide cleanup statistics
        """
        slide_stats = {
            'slide_index': slide_idx,
            'non_placeholders_removed': 0,
            'empty_placeholders_hidden': 0,
            'empty_placeholders_deleted': 0,
            'shapes_before': len(slide.shapes),
            'shapes_after': 0
        }
        
        # Step 1: Remove non-placeholder shapes
        if remove_non_placeholders:
            count = self._remove_non_placeholder_shapes(slide)
            slide_stats['non_placeholders_removed'] = count
        
        # Step 2: Handle empty placeholders
        if hide_empty_placeholders:
            hidden, deleted = self._handle_empty_placeholders(slide)
            slide_stats['empty_placeholders_hidden'] = hidden
            slide_stats['empty_placeholders_deleted'] = deleted
        
        slide_stats['shapes_after'] = len(slide.shapes)
        
        return slide_stats
    
    def _remove_non_placeholder_shapes(self, slide) -> int:
        """
        Remove all non-placeholder shapes from a slide.
        
        Args:
            slide: PowerPoint slide object
            
        Returns:
            Number of shapes removed
        """
        shapes_to_remove = []
        removed_count = 0
        
        # First pass: identify shapes to remove
        for shape in slide.shapes:
            try:
                # Check if shape is a placeholder
                is_placeholder = hasattr(shape, 'is_placeholder') and shape.is_placeholder
                
                # Check if shape type is whitelisted
                is_whitelisted = False
                if hasattr(shape, 'shape_type'):
                    is_whitelisted = shape.shape_type in self.whitelist_shape_types
                
                # Mark for removal if not placeholder and not whitelisted
                if not is_placeholder and not is_whitelisted:
                    shapes_to_remove.append(shape)
                    
                    if self.verbose:
                        shape_info = self._get_shape_info(shape)
                        logger.debug(f"Marking for removal: {shape_info}")
                        
            except Exception as e:
                logger.warning(f"Error checking shape: {e}")
        
        # Second pass: remove marked shapes
        for shape in shapes_to_remove:
            try:
                # Get the shape's element
                sp = shape.element
                sp.getparent().remove(sp)
                removed_count += 1
                
                if self.verbose:
                    logger.debug(f"Removed non-placeholder shape")
                    
            except Exception as e:
                logger.warning(f"Failed to remove shape: {e}")
        
        return removed_count
    
    def _handle_empty_placeholders(self, slide) -> tuple:
        """
        Hide or delete empty placeholders from a slide.
        
        Args:
            slide: PowerPoint slide object
            
        Returns:
            Tuple of (hidden_count, deleted_count)
        """
        hidden_count = 0
        deleted_count = 0
        placeholders_to_delete = []
        
        for shape in slide.shapes:
            try:
                # Only process placeholders
                if not (hasattr(shape, 'is_placeholder') and shape.is_placeholder):
                    continue
                
                # Check if placeholder is empty
                is_empty = self._is_placeholder_empty(shape)
                
                if is_empty:
                    # Check if it's a title placeholder and we want to keep it
                    if self.keep_empty_title and self._is_title_placeholder(shape):
                        continue
                    
                    # Try to hide the placeholder first
                    if self._hide_placeholder(shape):
                        hidden_count += 1
                        if self.verbose:
                            logger.debug(f"Hidden empty placeholder: {self._get_placeholder_info(shape)}")
                    else:
                        # If hiding fails, mark for deletion
                        placeholders_to_delete.append(shape)
                        
            except Exception as e:
                logger.warning(f"Error handling placeholder: {e}")
        
        # Delete placeholders that couldn't be hidden
        for shape in placeholders_to_delete:
            try:
                sp = shape.element
                sp.getparent().remove(sp)
                deleted_count += 1
                
                if self.verbose:
                    logger.debug(f"Deleted empty placeholder")
                    
            except Exception as e:
                logger.warning(f"Failed to delete placeholder: {e}")
        
        return hidden_count, deleted_count
    
    def _is_placeholder_empty(self, shape) -> bool:
        """
        Check if a placeholder is empty.
        
        Args:
            shape: Shape object to check
            
        Returns:
            True if placeholder is empty, False otherwise
        """
        try:
            # Check text placeholders
            if hasattr(shape, 'text_frame') and shape.text_frame:
                text = shape.text_frame.text.strip()
                if text:
                    return False
            
            # Check if shape has text directly
            if hasattr(shape, 'text'):
                text = shape.text.strip() if shape.text else ""
                if text:
                    return False
            
            # Check picture placeholders
            if hasattr(shape, 'image') and shape.image:
                return False
            
            # Check if it's a picture placeholder without an image
            if hasattr(shape, 'placeholder_format'):
                ph_type = shape.placeholder_format.type
                # Picture placeholder types
                if ph_type in (PP_PLACEHOLDER.PICTURE, PP_PLACEHOLDER.BITMAP):
                    # If we got here, it means there's no image
                    return True
            
            # For text-based placeholders, if we got here, they're empty
            return True
            
        except Exception as e:
            logger.warning(f"Error checking if placeholder is empty: {e}")
            return False
    
    def _is_title_placeholder(self, shape) -> bool:
        """
        Check if a shape is a title placeholder.
        
        Args:
            shape: Shape object to check
            
        Returns:
            True if shape is a title placeholder
        """
        try:
            if hasattr(shape, 'placeholder_format'):
                ph_type = shape.placeholder_format.type
                return ph_type in (PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE)
            return False
        except:
            return False
    
    def _hide_placeholder(self, shape) -> bool:
        """
        Attempt to hide a placeholder using various methods.
        
        Args:
            shape: Shape object to hide
            
        Returns:
            True if successfully hidden, False otherwise
        """
        try:
            # Method 1: Set visibility to False
            if hasattr(shape, 'visible'):
                shape.visible = False
                return True
            
            # Method 2: Move off-slide
            if hasattr(shape, 'left') and hasattr(shape, 'top'):
                shape.left = Inches(-20)
                shape.top = Inches(-20)
                return True
            
            # Method 3: Set size to minimal
            if hasattr(shape, 'width') and hasattr(shape, 'height'):
                shape.width = Inches(0.01)
                shape.height = Inches(0.01)
                return True
            
            # Method 4: Clear text frame
            if hasattr(shape, 'text_frame') and shape.text_frame:
                shape.text_frame.clear()
                if hasattr(shape.text_frame, 'auto_size'):
                    try:
                        shape.text_frame.auto_size = MSO_AUTO_SIZE.NONE
                    except:
                        pass
                return True
            
            return False
            
        except Exception as e:
            logger.warning(f"Failed to hide placeholder: {e}")
            return False
    
    def _get_shape_info(self, shape) -> str:
        """Get descriptive information about a shape."""
        info_parts = []
        
        try:
            if hasattr(shape, 'name'):
                info_parts.append(f"name='{shape.name}'")
            
            if hasattr(shape, 'shape_type'):
                info_parts.append(f"type={shape.shape_type}")
            
            if hasattr(shape, 'is_placeholder'):
                info_parts.append(f"is_placeholder={shape.is_placeholder}")
            
            if hasattr(shape, 'text_frame') and shape.text_frame:
                text = shape.text_frame.text[:50] if shape.text_frame.text else ""
                if text:
                    info_parts.append(f"text='{text}...'")
        except:
            pass
        
        return f"Shape({', '.join(info_parts)})" if info_parts else "Shape(unknown)"
    
    def _get_placeholder_info(self, shape) -> str:
        """Get descriptive information about a placeholder."""
        info_parts = []
        
        try:
            if hasattr(shape, 'name'):
                info_parts.append(f"name='{shape.name}'")
            
            if hasattr(shape, 'placeholder_format'):
                ph_type = shape.placeholder_format.type
                info_parts.append(f"type={self._get_placeholder_type_name(ph_type)}")
        except:
            pass
        
        return f"Placeholder({', '.join(info_parts)})" if info_parts else "Placeholder(unknown)"
    
    def _get_placeholder_type_name(self, ph_type: int) -> str:
        """Get human-readable name for placeholder type."""
        type_names = {
            0: "MIXED",
            1: "TITLE",
            2: "BODY",
            3: "CENTER_TITLE",
            4: "SUBTITLE",
            5: "TITLE_ONLY",
            6: "DATE",
            7: "SLIDE_NUMBER",
            8: "FOOTER",
            9: "HEADER",
            10: "OBJECT",
            11: "CHART",
            12: "TABLE",
            13: "CLIP_ART",
            14: "ORG_CHART",
            15: "MEDIA",
            16: "SLIDE_IMAGE",
            17: "PICTURE",
            18: "BITMAP"
        }
        return type_names.get(ph_type, f"UNKNOWN({ph_type})")


def postprocess_presentation_file(
    input_path: str,
    output_path: Optional[str] = None,
    remove_non_placeholders: bool = True,
    hide_empty_placeholders: bool = True,
    whitelist_shape_types: Optional[Set[MSO_SHAPE_TYPE]] = None,
    keep_empty_title: bool = True,
    verbose: bool = False
) -> Dict[str, Any]:
    """
    Post-process a PowerPoint presentation file.
    
    Args:
        input_path: Path to input presentation
        output_path: Path to save processed presentation (if None, overwrites input)
        remove_non_placeholders: Remove shapes that are not placeholders
        hide_empty_placeholders: Hide or remove empty placeholders
        whitelist_shape_types: Set of shape types to keep even if not placeholders
        keep_empty_title: Whether to keep empty title placeholders
        verbose: Enable verbose logging
        
    Returns:
        Dictionary with cleanup statistics
    """
    if output_path is None:
        output_path = input_path
    
    # Load presentation
    prs = Presentation(input_path)
    
    # Create processor
    processor = PostProcessor(
        whitelist_shape_types=whitelist_shape_types,
        keep_empty_title=keep_empty_title,
        verbose=verbose
    )
    
    # Process presentation
    stats = processor.process_presentation(
        prs,
        remove_non_placeholders=remove_non_placeholders,
        hide_empty_placeholders=hide_empty_placeholders
    )
    
    # Save processed presentation
    prs.save(output_path)
    
    logger.info(f"Saved post-processed presentation to: {output_path}")
    
    return stats