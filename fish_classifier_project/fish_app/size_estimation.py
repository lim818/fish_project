"""
Utility functions for estimating fish size using reference objects.
Uses OpenCV for contour detection and measurement.
"""

import cv2
import numpy as np
import logging
from typing import Dict, List, Optional, Tuple, Union

logger = logging.getLogger('fish_app')

# Known reference object dimensions (in centimeters)
REFERENCE_OBJECTS = {
    'credit_card': {'width': 8.56, 'height': 5.398},  # Standard credit card size
    'coin_quarter': {'diameter': 2.426},  # US Quarter
    'coin_penny': {'diameter': 1.905},  # US Penny
}

def detect_reference_object(image: np.ndarray, reference_type: str = 'credit_card') -> Optional[Dict]:
    """
    Detect a reference object in the image using contour detection and shape matching.
    
    Args:
        image: BGR image (OpenCV format)
        reference_type: Type of reference object to look for ('credit_card', 'coin_quarter', 'coin_penny')
    
    Returns:
        Dictionary with contour and dimensions if found, None otherwise
    """
    try:
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Blur and threshold
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        thresh = cv2.threshold(blurred, 60, 255, cv2.THRESH_BINARY)[1]
        
        # Find contours
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        if not contours:
            logger.warning("No contours found in image")
            return None
            
        reference_dims = REFERENCE_OBJECTS.get(reference_type)
        if not reference_dims:
            logger.error(f"Unknown reference type: {reference_type}")
            return None
            
        # For each contour, check if it matches reference object shape
        for contour in contours:
            # Get the rotated rectangle that bounds the contour
            rect = cv2.minAreaRect(contour)
            box = cv2.boxPoints(rect)
            box = np.int32(box)
            
            # Get width and height of the rectangle
            width = rect[1][0]
            height = rect[1][1]
            
            # Skip if width or height is zero
            if width <= 0 or height <= 0:
                continue
            
            if reference_type == 'credit_card':
                # Check aspect ratio for credit card (roughly 1.586)
                aspect_ratio = max(width, height) / min(width, height)
                expected_ratio = REFERENCE_OBJECTS['credit_card']['width'] / REFERENCE_OBJECTS['credit_card']['height']
                
                if abs(aspect_ratio - expected_ratio) < 0.2:  # Allow some tolerance
                    return {
                        'contour': box,
                        'pixels_per_cm': max(width, height) / REFERENCE_OBJECTS['credit_card']['width'],
                        'reference_type': reference_type
                    }
            
            elif 'coin' in reference_type:
                # For coins, check if contour is roughly circular
                area = cv2.contourArea(contour)
                perimeter = cv2.arcLength(contour, True)
                
                # Skip if perimeter is zero to avoid division by zero
                if perimeter <= 0:
                    continue
                    
                circularity = 4 * np.pi * area / (perimeter * perimeter)
                
                if 0.8 < circularity < 1.2:  # Allow some tolerance
                    diameter = max(width, height)
                    return {
                        'contour': box,
                        'pixels_per_cm': diameter / reference_dims['diameter'],
                        'reference_type': reference_type
                    }
        
        logger.warning(f"No matching {reference_type} found in image")
        return None
        
    except Exception as e:
        logger.error(f"Error detecting reference object: {str(e)}", exc_info=True)
        return None

def estimate_fish_size(image: np.ndarray, fish_bbox: List[int], 
                      reference_info: Dict) -> Optional[Dict[str, float]]:
    """
    Estimate fish size using detected reference object for scale.
    
    Args:
        image: BGR image (OpenCV format)
        fish_bbox: Bounding box [x1, y1, x2, y2]
        reference_info: Dictionary with reference object info (from detect_reference_object)
    
    Returns:
        Dictionary with estimated dimensions in centimeters
    """
    try:
        if not reference_info or 'pixels_per_cm' not in reference_info:
            logger.warning("No reference object info provided")
            return None
            
        # Get fish dimensions in pixels
        fish_width = fish_bbox[2] - fish_bbox[0]
        fish_height = fish_bbox[3] - fish_bbox[1]
        
        # Convert to centimeters
        pixels_per_cm = reference_info['pixels_per_cm']
        length_cm = max(fish_width, fish_height) / pixels_per_cm
        width_cm = min(fish_width, fish_height) / pixels_per_cm
        
        # Estimate diagonal length for more accurate size
        diagonal_pixels = np.sqrt(fish_width**2 + fish_height**2)
        diagonal_cm = diagonal_pixels / pixels_per_cm
        
        return {
            'length_cm': round(length_cm, 1),
            'width_cm': round(width_cm, 1),
            'diagonal_cm': round(diagonal_cm, 1),
            'pixels_per_cm': round(pixels_per_cm, 2),
            'reference_type': reference_info['reference_type']
        }
        
    except Exception as e:
        logger.error(f"Error estimating fish size: {str(e)}", exc_info=True)
        return None

def draw_size_estimation(image: np.ndarray, fish_bbox: List[int], 
                        size_data: Dict[str, float], 
                        reference_info: Dict) -> np.ndarray:
    """
    Draw size estimation visualization on the image.
    
    Args:
        image: BGR image to draw on
        fish_bbox: Bounding box [x1, y1, x2, y2]
        size_data: Size estimation data from estimate_fish_size
        reference_info: Reference object info from detect_reference_object
    
    Returns:
        Image with size estimation visualization
    """
    try:
        img_copy = image.copy()
        
        # Draw fish bounding box
        cv2.rectangle(img_copy, 
                     (fish_bbox[0], fish_bbox[1]), 
                     (fish_bbox[2], fish_bbox[3]), 
                     (0, 255, 0), 2)
        
        # Draw reference object contour and label
        if 'contour' in reference_info:
            # Draw the contour
            cv2.drawContours(img_copy, [reference_info['contour']], 0, (0, 0, 255), 2)
            
            # Get bounding box center for reference label
            ref_center = np.mean(reference_info['contour'], axis=0).astype(int)
            
            # Add reference object label
            ref_label = f"{reference_info['reference_type']} detected"
            cv2.putText(img_copy, 
                       ref_label,
                       (ref_center[0] - 60, ref_center[1] - 15),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
            
            # Add scale factor
            scale_label = f"Scale: {reference_info['pixels_per_cm']:.1f} px/cm"
            cv2.putText(img_copy,
                       scale_label,
                       (ref_center[0] - 60, ref_center[1] + 15),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        
        # Add fish size labels
        text_y = fish_bbox[1] - 10
        cv2.putText(img_copy, 
                   f"Length: {size_data['length_cm']:.1f}cm", 
                   (fish_bbox[0], text_y),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # Add width measurement
        cv2.putText(img_copy,
                   f"Width: {size_data['width_cm']:.1f}cm",
                   (fish_bbox[0], text_y + 25),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                   
        return img_copy
        
    except Exception as e:
        logger.error(f"Error drawing size estimation: {str(e)}", exc_info=True)
        return image  # Return original image if drawing fails