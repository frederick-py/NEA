def search_products(products, search_term, search_fields):
    if not search_term:
        return products
    
    search_term = search_term.lower().strip()
    results = []
    
    for product in products:
        for field in search_fields:
            field_value = str(product.get(field, '')).lower()
            if search_term in field_value:
                results.append(product)
                break  # Doesnt add same product twice
    
    return results


def filter_by_price_range(products, min_price=None, max_price=None, price_field='price'):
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
        
        # For strings, convert to lowercase for case insensitive sorting
        if isinstance(value, str):
            return value.lower()
        
        return value
    
    return sorted(products, key=get_sort_key, reverse=reverse)


def check_battery_kit_compatibility(battery, kit):
    if not battery or not kit:
        return {'compatible': True, 'message': ''}
    
    # helper functions inside the top level module


def _extract_voltage(text):
    if not text:
        return ''
    import re
    m = re.search(r"(\d{2,3})\s*[Vv]", str(text))
    return m.group(1) if m else ''


def _allowed_kit_voltages(battery_v):
    if not battery_v:
        return []
    if battery_v == '72':
        return ['72']
    if battery_v == '52':
        return ['52']
    if battery_v == '48':
        return ['48', '52', '72']
    # fall back to exact match
    return [battery_v]


def check_battery_kit_compatibility(battery, kit):
    if not battery or not kit:
        return {'compatible': True, 'message': ''}

    # extract voltages from whichever field exists
    battery_voltage = battery.get('voltage') or battery.get('name', '')
    kit_voltage = kit.get('voltage') or kit.get('kit_name', '')

    battery_v = _extract_voltage(battery_voltage)
    kit_v = _extract_voltage(kit_voltage)

    if not battery_v or not kit_v:
        return {'compatible': True, 'message': 'Voltage information unavailable'}

    allowed = _allowed_kit_voltages(battery_v)
    if kit_v in allowed:
        # exact/allowed match
        return {
            'compatible': True,
            'message': f'Compatible: Battery {battery_v}V / Kit {kit_v}V'
        }
    else:
        return {
            'compatible': False,
            'message': f'Warning: Voltage mismatch! Battery: {battery_v}V, Kit: {kit_v}V'
        }



def calculate_build_price(frame_price, battery_price, kit_price, extras_prices):
    def parse_price(price_str, item_name):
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
    if not battery or not all_kits:
        return all_kits

    battery_voltage = battery.get('voltage') or battery.get('name', '')
    battery_v = _extract_voltage(battery_voltage)

    if not battery_v:
        return all_kits

    allowed = _allowed_kit_voltages(battery_v)
    compatible = []

    for kit in all_kits:
        # kits coming from DB may not include a 'voltage' field so fall back to name
        kit_voltage = kit.get('voltage') or kit.get('kit_name', '')
        kit_v = _extract_voltage(kit_voltage)
        if kit_v in allowed:
            compatible.append(kit)

    return sort_products(compatible, sort_by='price', reverse=False)
