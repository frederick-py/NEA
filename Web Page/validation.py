"""
Validation module for user inputs and data integrity
Provides server-side validation for security and data quality
"""

import re


def validate_email(email):
    """
    Validates email format using regex pattern
    
    Args:
        email: Email string to validate
    
    Returns:
        dict with 'valid' (bool) and 'message' (str)
    """
    if not email:
        return {'valid': False, 'message': 'Email is required'}
    
    # RFC 5322 simplified email regex
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    
    if re.match(pattern, email):
        return {'valid': True, 'message': 'Valid email'}
    else:
        return {'valid': False, 'message': 'Invalid email format'}


def validate_build_name(build_name):
    """
    Validates build name for saved builds
    
    Args:
        build_name: Build name string
    
    Returns:
        dict with 'valid' (bool) and 'message' (str)
    """
    if not build_name or not build_name.strip():
        return {'valid': False, 'message': 'Build name cannot be empty'}
    
    if len(build_name) < 3:
        return {'valid': False, 'message': 'Build name must be at least 3 characters'}
    
    if len(build_name) > 50:
        return {'valid': False, 'message': 'Build name must be 50 characters or less'}
    
    # Check for invalid characters
    if not re.match(r'^[a-zA-Z0-9\s\-_]+$', build_name):
        return {'valid': False, 'message': 'Build name can only contain letters, numbers, spaces, hyphens and underscores'}
    
    return {'valid': True, 'message': 'Valid build name'}


def sanitize_input(user_input):
    """
    Sanitizes user input to prevent XSS and injection attacks
    
    Args:
        user_input: String from user
    
    Returns:
        Sanitized string
    """
    if not user_input:
        return ''
    
    # Remove potential HTML tags
    sanitized = re.sub(r'<[^>]*>', '', str(user_input))
    
    # Remove potential SQL injection characters
    dangerous_chars = ["'", '"', ';', '--', '/*', '*/', 'xp_', 'sp_']
    for char in dangerous_chars:
        sanitized = sanitized.replace(char, '')
    
    return sanitized.strip()


def validate_price(price_str):
    """
    Validates price format and range
    
    Args:
        price_str: Price string (may include £)
    
    Returns:
        dict with 'valid' (bool), 'message' (str), 'value' (float or None)
    """
    if not price_str:
        return {'valid': False, 'message': 'Price is required', 'value': None}
    
    # Remove £ symbol and whitespace
    clean_price = str(price_str).replace('£', '').strip()
    
    try:
        price = float(clean_price)
        
        if price < 0:
            return {'valid': False, 'message': 'Price cannot be negative', 'value': None}
        
        if price > 100000:
            return {'valid': False, 'message': 'Price exceeds maximum allowed', 'value': None}
        
        return {'valid': True, 'message': 'Valid price', 'value': round(price, 2)}
    
    except ValueError:
        return {'valid': False, 'message': 'Invalid price format', 'value': None}


def validate_form_data(form_data, required_fields):
    """
    Validates form submission data
    
    Args:
        form_data: Dictionary of form data
        required_fields: List of required field names
    
    Returns:
        dict with 'valid' (bool), 'errors' (list of error messages)
    """
    errors = []
    
    for field in required_fields:
        value = form_data.get(field)
        
        if value is None or (isinstance(value, str) and not value.strip()):
            errors.append(f'{field.replace("_", " ").title()} is required')
    
    return {
        'valid': len(errors) == 0,
        'errors': errors
    }


def validate_search_query(query):
    """
    Validates search query to prevent injection
    
    Args:
        query: Search query string
    
    Returns:
        dict with 'valid' (bool), 'message' (str), 'sanitized' (str)
    """
    if not query:
        return {'valid': True, 'message': '', 'sanitized': ''}
    
    if len(query) > 100:
        return {'valid': False, 'message': 'Search query too long (max 100 characters)', 'sanitized': ''}
    
    # Sanitize the query
    sanitized = sanitize_input(query)
    
    return {'valid': True, 'message': 'Valid search query', 'sanitized': sanitized}


def validate_quantity(quantity_str):
    """
    Validates quantity for shopping cart
    
    Args:
        quantity_str: Quantity as string
    
    Returns:
        dict with 'valid' (bool), 'message' (str), 'value' (int or None)
    """
    try:
        quantity = int(quantity_str)
        
        if quantity < 1:
            return {'valid': False, 'message': 'Quantity must be at least 1', 'value': None}
        
        if quantity > 99:
            return {'valid': False, 'message': 'Quantity cannot exceed 99', 'value': None}
        
        return {'valid': True, 'message': 'Valid quantity', 'value': quantity}
    
    except (ValueError, TypeError):
        return {'valid': False, 'message': 'Invalid quantity format', 'value': None}
