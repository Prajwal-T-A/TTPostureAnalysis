"""
Utility functions for coaching endpoints.
Provides request validation and response formatting.
"""

from flask import jsonify
from typing import Dict, Any, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


def validate_request_data(data: Dict[str, Any], required_fields: List[str]) -> Dict[str, Any]:
    """
    Validate request data for required fields.
    
    Args:
        data: Request data dictionary
        required_fields: List of required field names
        
    Returns:
        Dictionary with validation results
    """
    missing_fields = []
    
    for field in required_fields:
        if field not in data or data[field] is None or data[field] == "":
            missing_fields.append(field)
    
    return {
        'valid': len(missing_fields) == 0,
        'missing_fields': missing_fields
    }


def format_response(success: bool, data: Optional[Dict[str, Any]] = None, 
                   message: str = "", status_code: int = 200) -> Tuple[Dict[str, Any], int]:
    """
    Format standardized API response.
    
    Args:
        success: Whether the operation was successful
        data: Response data (optional)
        message: Response message
        status_code: HTTP status code
        
    Returns:
        Tuple of (response_dict, status_code)
    """
    response = {
        'success': success,
        'message': message,
        'timestamp': None  # Will be set by jsonify
    }
    
    if data is not None:
        response['data'] = data
    
    # Add timestamp
    from datetime import datetime
    response['timestamp'] = datetime.utcnow().isoformat()
    
    return jsonify(response), status_code


def validate_session_data(session_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate session data structure for posture analysis.
    
    Args:
        session_data: Session data dictionary
        
    Returns:
        Validation result with details
    """
    validation_result = {
        'valid': True,
        'errors': [],
        'warnings': []
    }
    
    # Check session_id
    if 'session_id' not in session_data or not session_data['session_id']:
        validation_result['valid'] = False
        validation_result['errors'].append('session_id is required')
    
    # Check video_data
    if 'video_data' not in session_data:
        validation_result['valid'] = False
        validation_result['errors'].append('video_data is required')
    elif not session_data['video_data']:
        validation_result['valid'] = False
        validation_result['errors'].append('video_data cannot be empty')
    
    # Check imu_data
    if 'imu_data' not in session_data:
        validation_result['valid'] = False
        validation_result['errors'].append('imu_data is required')
    elif not session_data['imu_data']:
        validation_result['valid'] = False
        validation_result['errors'].append('imu_data cannot be empty')
    
    # Optional fields validation
    if 'player_id' in session_data and not session_data['player_id']:
        validation_result['warnings'].append('player_id is empty, using anonymous')
    
    return validation_result


def sanitize_input_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Sanitize input data to prevent injection attacks.
    
    Args:
        data: Input data dictionary
        
    Returns:
        Sanitized data dictionary
    """
    sanitized = {}
    
    for key, value in data.items():
        if isinstance(value, str):
            # Basic sanitization - remove potentially dangerous characters
            sanitized_value = value.strip()
            # Remove null bytes and control characters
            sanitized_value = ''.join(char for char in sanitized_value if ord(char) >= 32 or char in '\t\n\r')
            sanitized[key] = sanitized_value
        else:
            sanitized[key] = value
    
    return sanitized


def log_request_info(endpoint: str, data: Dict[str, Any], user_id: Optional[str] = None):
    """
    Log request information for debugging and monitoring.
    
    Args:
        endpoint: API endpoint name
        data: Request data (sensitive data will be masked)
        user_id: User identifier (optional)
    """
    # Mask sensitive data
    masked_data = {}
    sensitive_fields = ['video_data', 'imu_data', 'password', 'token']
    
    for key, value in data.items():
        if key in sensitive_fields:
            if isinstance(value, str) and len(value) > 20:
                masked_data[key] = f"{value[:10]}...{value[-10:]} (length: {len(value)})"
            else:
                masked_data[key] = "[MASKED]"
        else:
            masked_data[key] = value
    
    logger.info(f"Request to {endpoint} - User: {user_id or 'anonymous'} - Data keys: {list(masked_data.keys())}")


def create_error_response(error_type: str, message: str, details: Optional[Dict] = None) -> Dict[str, Any]:
    """
    Create standardized error response.
    
    Args:
        error_type: Type of error (validation, processing, etc.)
        message: Error message
        details: Additional error details (optional)
        
    Returns:
        Error response dictionary
    """
    error_response = {
        'error_type': error_type,
        'message': message,
        'timestamp': None  # Will be set when used
    }
    
    if details:
        error_response['details'] = details
    
    return error_response