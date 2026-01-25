"""
Algorithms module for e-bike configurator
Contains search, filter, sort, and compatibility checking algorithms
"""

def search_products(products, search_term, search_fields):
    """
    Search algorithm: filters products based on search term
    Uses case-insensitive substring matching across multiple fields
    
    Args:
        products: List of product dictionaries
        search_term: String to search for
        search_fields: List of field names to search in
    
    Returns:
        List of matching products
    """
    if not search_term:
        return products
    
    search_term = search_term.lower().strip()
    results = []
    
    for product in products:
        for field in search_fields:
            field_value = str(product.get(field, '')).lower()
            if search_term in field_value:
                results.append(product)
                break  # Don't add same product twice
    
    return results


def filter_by_price_range(products, min_price=None, max_price=None, price_field='price'):
    """
    Filter algorithm: returns products within price range
    Handles £ symbol and converts to float for comparison
    
    Args:
        products: List of product dictionaries
        min_price: Minimum price (float or None)
        max_price: Maximum price (float or None)
        price_field: Name of the price field
    
    Returns:
        List of products within price range
    """
    if min_price is None and max_price is None:
        return products
    
    filtered = []
    
    for product in products:
        price_str = product.get(price_field, '0')
        
        # Remove £ symbol and convert to float
        try:
            price = float(str(price_str).replace('£', '').strip())
        except (ValueError, AttributeError):
            continue
        
        # Apply filters
        if min_price is not None and price < min_price:
            continue
        if max_price is not None and price > max_price:
            continue
        
        filtered.append(product)
    
    return filtered


def sort_products(products, sort_by='price', reverse=False, price_field='price'):
    """
    Sorting algorithm: sorts products by specified field
    Uses Python's built-in Timsort (hybrid merge/insertion sort)
    
    Args:
        products: List of product dictionaries
        sort_by: Field name to sort by
        reverse: True for descending, False for ascending
        price_field: Name of price field (for special handling)
    
    Returns:
        Sorted list of products
    """
    if not products:
        return products
    
    def get_sort_key(product):
        value = product.get(sort_by, '')
        
        # Special handling for price fields
        if sort_by == price_field or 'price' in sort_by.lower():
            try:
                return float(str(value).replace('£', '').strip())
            except (ValueError, AttributeError):
                return 0
        
        # For strings, convert to lowercase for case-insensitive sorting
        if isinstance(value, str):
            return value.lower()
        
        return value
    
    return sorted(products, key=get_sort_key, reverse=reverse)


def check_battery_kit_compatibility(battery, kit):
    """
    Compatibility checking algorithm: validates battery and kit voltage match
    Critical for e-bike safety - mismatched voltage can damage components
    
    Args:
        battery: Battery dictionary with 'voltage' field
        kit: Kit dictionary with 'voltage' field
    
    Returns:
        dict with 'compatible' (bool) and 'message' (str)
    """
    if not battery or not kit:
        return {'compatible': True, 'message': ''}
    
    battery_voltage = str(battery.get('voltage', '')).strip().upper()
    kit_voltage = str(kit.get('voltage', '')).strip().upper()
    
    if not battery_voltage or not kit_voltage:
        return {'compatible': True, 'message': 'Voltage information unavailable'}
    
    # Extract numeric voltage (e.g., "48V" -> "48")
    battery_v = ''.join(filter(str.isdigit, battery_voltage))
    kit_v = ''.join(filter(str.isdigit, kit_voltage))
    
    if battery_v and kit_v:
        if battery_v == kit_v:
            return {
                'compatible': True, 
                'message': f'✓ Compatible: Both {battery_v}V'
            }
        else:
            return {
                'compatible': False,
                'message': f'⚠ Warning: Voltage mismatch! Battery: {battery_v}V, Kit: {kit_v}V'
            }
    
    return {'compatible': True, 'message': ''}


def calculate_build_price(frame_price, battery_price, kit_price, extras_prices):
    """
    Price calculation algorithm with validation
    Ensures all prices are valid numbers and calculates total
    
    Args:
        frame_price: Frame price string (may include £)
        battery_price: Battery price string
        kit_price: Kit price string
        extras_prices: List of extra component price strings
    
    Returns:
        dict with 'total' (float), 'subtotals' (dict), 'errors' (list)
    """
    def parse_price(price_str, item_name):
        """Helper to parse price string to float"""
        try:
            return float(str(price_str).replace('£', '').strip())
        except (ValueError, AttributeError, TypeError):
            return None
    
    errors = []
    subtotals = {}
    
    # Parse core components
    frame_val = parse_price(frame_price, 'frame')
    battery_val = parse_price(battery_price, 'battery')
    kit_val = parse_price(kit_price, 'kit')
    
    if frame_val is None:
        errors.append('Invalid frame price')
        frame_val = 0
    if battery_val is None:
        errors.append('Invalid battery price')
        battery_val = 0
    if kit_val is None:
        errors.append('Invalid kit price')
        kit_val = 0
    
    subtotals['frame'] = frame_val
    subtotals['battery'] = battery_val
    subtotals['kit'] = kit_val
    
    # Parse extras
    extras_total = 0
    for i, extra_price in enumerate(extras_prices):
        extra_val = parse_price(extra_price, f'extra_{i}')
        if extra_val is not None:
            extras_total += extra_val
    
    subtotals['extras'] = extras_total
    
    # Calculate total
    total = frame_val + battery_val + kit_val + extras_total
    
    return {
        'total': round(total, 2),
        'subtotals': subtotals,
        'errors': errors
    }


def validate_product_data(product_dict, required_fields):
    """
    Validation algorithm: checks if product has all required fields
    Returns detailed validation results
    
    Args:
        product_dict: Dictionary of product data
        required_fields: List of required field names
    
    Returns:
        dict with 'valid' (bool), 'missing_fields' (list), 'empty_fields' (list)
    """
    missing_fields = []
    empty_fields = []
    
    for field in required_fields:
        if field not in product_dict:
            missing_fields.append(field)
        elif not product_dict[field] or str(product_dict[field]).strip() == '':
            empty_fields.append(field)
    
    return {
        'valid': len(missing_fields) == 0 and len(empty_fields) == 0,
        'missing_fields': missing_fields,
        'empty_fields': empty_fields
    }


def recommend_compatible_kits(battery, all_kits):
    """
    Recommendation algorithm: suggests compatible kits for selected battery
    Uses voltage matching to filter options
    
    Args:
        battery: Selected battery dictionary
        all_kits: List of all available kits
    
    Returns:
        List of compatible kits sorted by price
    """
    if not battery or not all_kits:
        return all_kits
    
    battery_voltage = str(battery.get('voltage', '')).strip().upper()
    battery_v = ''.join(filter(str.isdigit, battery_voltage))
    
    if not battery_v:
        return all_kits
    
    compatible = []
    
    for kit in all_kits:
        kit_voltage = str(kit.get('voltage', '')).strip().upper()
        kit_v = ''.join(filter(str.isdigit, kit_voltage))
        
        if kit_v == battery_v:
            compatible.append(kit)
    
    # Sort by price (ascending)
    return sort_products(compatible, sort_by='price', reverse=False)
