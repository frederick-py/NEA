import os
import json
import pandas as pd
from flask import Flask, render_template, request, redirect, session, jsonify
from db.database import get_db_connection, init_db  
from algorithms import (
    search_products, filter_by_price_range, sort_products,
    check_battery_kit_compatibility, calculate_build_price,
    validate_product_data, recommend_compatible_kits,
    _extract_voltage, _allowed_kit_voltages
)
from validation import (
    validate_build_name, sanitize_input, validate_search_query
)
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'your-secret-key-change-this-in-production')

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_DIR = os.path.join(BASE_DIR, 'json')
STATIC_DIR = os.path.join(BASE_DIR, 'static')
SAVED_BUILDS_FILE = os.path.join(JSON_DIR, 'saved_builds.json')

FIREBASE_CONFIG = {
    'apiKey': os.getenv('FIREBASE_API_KEY', ''),
    'authDomain': os.getenv('FIREBASE_AUTH_DOMAIN', ''),
    'projectId': os.getenv('FIREBASE_PROJECT_ID', ''),
    'storageBucket': os.getenv('FIREBASE_STORAGE_BUCKET', ''),
    'messagingSenderId': os.getenv('FIREBASE_MESSAGING_SENDER_ID', ''),
    'appId': os.getenv('FIREBASE_APP_ID', ''),
    'measurementId': os.getenv('FIREBASE_MEASUREMENT_ID', ''),
}


@app.context_processor
def inject_firebase_config():
    return {'firebase_config': FIREBASE_CONFIG}


def _load_saved_builds():
    try:
        with open(SAVED_BUILDS_FILE, 'r') as builds_file:
            builds = json.load(builds_file)
            return builds if isinstance(builds, list) else []
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def _write_saved_builds(builds):
    with open(SAVED_BUILDS_FILE, 'w') as builds_file:
        json.dump(builds, builds_file, indent=2)


def _get_session_auth_user():
    auth_user = session.get('auth_user')
    return auth_user if isinstance(auth_user, dict) else None


def _get_current_user_email():
    auth_user = _get_session_auth_user() or {}
    return str(auth_user.get('email') or '').strip().lower()


def _get_current_user_id():
    auth_user = _get_session_auth_user() or {}
    user_id = str(auth_user.get('uid') or '').strip()
    if user_id:
        return user_id
    return _get_current_user_email()


def _build_owned_by_user(build, user_id, user_email=''):
    owner_id = str(build.get('owner_id') or '').strip()
    owner_email = str(build.get('owner_email') or '').strip().lower()

    if owner_id and user_id:
        return owner_id == user_id
    if owner_email and user_email:
        return owner_email == user_email
    return False


def _filter_builds_for_user(builds, user_id, user_email=''):
    visible_builds = []
    for index, build in enumerate(builds):
        if _build_owned_by_user(build, user_id, user_email):
            build_copy = dict(build)
            build_copy['storage_index'] = index
            visible_builds.append(build_copy)
    return visible_builds


def _resolve_owned_build_index(build_index, builds, user_id, user_email=''):
    if 0 <= build_index < len(builds) and _build_owned_by_user(builds[build_index], user_id, user_email):
        return build_index

    owned_indexes = [
        index for index, build in enumerate(builds)
        if _build_owned_by_user(build, user_id, user_email)
    ]
    if 0 <= build_index < len(owned_indexes):
        return owned_indexes[build_index]
    return None


def _current_user_owns_build(build_index):
    user_id = _get_current_user_id()
    user_email = _get_current_user_email()
    if not user_id and not user_email:
        return None, None, []

    builds = _load_saved_builds()
    resolved_index = _resolve_owned_build_index(build_index, builds, user_id, user_email)
    if resolved_index is None:
        return None, None, builds
    return builds[resolved_index], resolved_index, builds

def _normalise_frame_image(row, index):
    img = (row.get('image_url') or '').strip()
    if img:
        if img.lower().startswith(('http://', 'https://')):
            return f'ProductImages/Frame{index+1}.png'
        full = os.path.join(STATIC_DIR, img)
        if os.path.exists(full):
            return img
    return f'ProductImages/Frame{index+1}.png'

def _overlay_image(base_img, count):
    """
    Try to append 'X' characters to a local image name; if the resulting
    file isnâ€™t present, or the base is a URL, return the base unchanged.
    """
    if not base_img:
        base_img = 'ProductImages/Frame1.png'
    if base_img.lower().startswith(('http://', 'https://')):
        return base_img                          # donâ€™t touch remote URLs
    base, ext = os.path.splitext(base_img)
    candidate = f"{base}{'X'*count}{ext}"
    full = os.path.join(STATIC_DIR, candidate)
    return candidate if os.path.exists(full) else base_img

def _normalise_image_path(img):
    if img and not img.lower().startswith(('http://', 'https://')):
        full = os.path.join(STATIC_DIR, img)
        if os.path.exists(full):
            return img
    return 'ProductImages/Frame1.png'

init_db()

def get_all_frames():
    conn = get_db_connection()
    frames = conn.execute('SELECT * FROM frames').fetchall()
    conn.close()
    return [dict(row) for row in frames]

def get_frame_by_id(frame_id):
    conn = get_db_connection()
    frame = conn.execute('SELECT * FROM frames WHERE row_id = ?', (frame_id,)).fetchone()
    conn.close()
    return dict(frame) if frame else None

def get_all_batteries():
    conn = get_db_connection()
    batteries = conn.execute('SELECT * FROM batteries').fetchall()
    conn.close()
    return [dict(row) for row in batteries]

def get_battery_by_id(battery_id):
    conn = get_db_connection()
    battery = conn.execute('SELECT * FROM batteries WHERE row_id = ?', (battery_id,)).fetchone()
    conn.close()
    return dict(battery) if battery else None

def get_all_kits():
    conn = get_db_connection()
    kits = conn.execute('SELECT * FROM kits').fetchall()
    conn.close()
    results = []
    for row in kits:
        k = dict(row)
        if not k.get('voltage'):
            k['voltage'] = _extract_voltage(k.get('kit_name', ''))
        results.append(k)
    return results

def get_kit_by_id(kit_id):
    conn = get_db_connection()
    kit = conn.execute('SELECT * FROM kits WHERE row_id = ?', (kit_id,)).fetchone()
    conn.close()
    if kit:
        k = dict(kit)
        if not k.get('voltage'):
            k['voltage'] = _extract_voltage(k.get('kit_name', ''))
        return k
    return None

def get_products_by_table(table_name):
    conn = get_db_connection()
    products = conn.execute(f'SELECT * FROM {table_name}').fetchall()
    conn.close()
    return [dict(row) for row in products]


EXTRA_LINK_CONFIG = {
    'brakes': ('brakes', 'brake_name', 'brake_link'),
    'tires': ('tires', 'tire_name', 'tire_link'),
    'seat': ('seats', 'seat_name', 'seat_link'),
    'pegs': ('pegs', 'peg_name', 'peg_link'),
    'lights': ('lights', 'light_name', 'light_link'),
    'brake_rotors': ('brakerotors', 'rotor_name', 'rotor_link'),
    'fork': ('forks', 'fork_name', 'fork_link'),
    'grips': ('grips', 'grip_name', 'grip_link'),
    'battery_bag': ('batterybags', 'bag_name', 'bag_link'),
    'front_plate': ('frontplate', 'frontplate_name', 'plate_link')
}


def _normalize_extra_key(extra_key):
    return str(extra_key or '').strip().lower().replace(' ', '_')


def resolve_extra_link(extra_key, name_val):
    if not name_val:
        return ''
    cfg = EXTRA_LINK_CONFIG.get(_normalize_extra_key(extra_key))
    if not cfg:
        return ''
    table, name_col, link_col = cfg
    products = get_products_by_table(table)
    for product in products:
        if product.get(name_col) == name_val:
            return product.get(link_col, '')
    return ''


def resolve_frame_details(frame_name, frame_colour='', preferred_link=''):
    resolved_colour = frame_colour or ''
    resolved_link = preferred_link or ''

    if not frame_name:
        return resolved_colour, resolved_link

    frames = get_all_frames()

    # First try exact name + colour.
    if not resolved_link and resolved_colour:
        for frame in frames:
            if frame.get('product_name') == frame_name and frame.get('colour') == resolved_colour:
                resolved_link = frame.get('product_link', '')
                break

    # Then fall back to name-only and recover colour for legacy data.
    if not resolved_link:
        for frame in frames:
            if frame.get('product_name') == frame_name:
                if not resolved_colour:
                    resolved_colour = frame.get('colour', '')
                resolved_link = frame.get('product_link', '')
                break

    return resolved_colour, resolved_link


def resolve_battery_link(battery_name, preferred_link=''):
    if preferred_link:
        return preferred_link
    if not battery_name:
        return ''
    for battery in get_all_batteries():
        if battery.get('name') == battery_name:
            return battery.get('battery_link', '')
    return ''


def resolve_kit_link(kit_name, preferred_link=''):
    if preferred_link:
        return preferred_link
    if not kit_name:
        return ''
    for kit in get_all_kits():
        if kit.get('kit_name') == kit_name:
            return kit.get('kit_link', '')
    return ''


def _parse_price(value):
    if value is None:
        return 0.0
    try:
        return float(str(value).replace('Â£', '').replace('$', '').replace(',', '').strip())
    except (ValueError, TypeError):
        return 0.0


def calculate_cart_total(cart_items):
    total_price = 0.0
    for item in cart_items:
        total_price += _parse_price(item.get('frame', {}).get('price'))
        total_price += _parse_price(item.get('battery', {}).get('price'))
        total_price += _parse_price(item.get('kit', {}).get('price'))
        for extra_data in item.get('extras', {}).values():
            total_price += _parse_price(extra_data.get('price'))
    return total_price

# Product configuration for all optional extras
PRODUCT_CONFIGS = {
    'brakes': {
        'table': 'brakes',
        'name_col': 'brake_name',
        'price_col': 'brake_price',
        'form_key': 'brake_option',
        'selection_keys': ('brake_name', 'brake_price'),
        'list_keys': ('brake_name', 'brake_price')
    },
    'tires': {
        'table': 'tires',
        'name_col': 'tire_name',
        'price_col': 'tire_price',
        'form_key': 'tire_option',
        'selection_keys': ('tire_name', 'tire_price'),
        'list_keys': ('tire_name', 'tire_price')
    },
    'seats': {
        'table': 'seats',
        'name_col': 'seat_name',
        'price_col': 'seat_price',
        'form_key': 'seat_option',
        'selection_keys': ('seat_name', 'seat_price'),
        'list_keys': ('seat_name', 'seat_price')
    },
    'pegs': {
        'table': 'pegs',
        'name_col': 'peg_name',
        'price_col': 'peg_price',
        'form_key': 'peg_option',
        'selection_keys': ('peg_name', 'peg_price'),
        'list_keys': ('peg_name', 'peg_price')
    },
    'lights': {
        'table': 'lights',
        'name_col': 'light_name',
        'price_col': 'light_price',
        'form_key': 'light_option',
        'selection_keys': ('light_name', 'light_price'),
        'list_keys': ('light_name', 'light_price')
    },
    'brakerotors': {
        'table': 'brakerotors',
        'name_col': 'rotor_name',
        'price_col': 'rotor_price',
        'form_key': 'brakerotor_option',
        'selection_keys': ('brakerotor_name', 'brakerotor_price'),
        'list_keys': ('rotor_name', 'rotor_price')
    },
    'forks': {
        'table': 'forks',
        'name_col': 'fork_name',
        'price_col': 'fork_price',
        'form_key': 'fork_option',
        'selection_keys': ('fork_name', 'fork_price'),
        'list_keys': ('fork_name', 'fork_price')
    },
    'grips': {
        'table': 'grips',
        'name_col': 'grip_name',
        'price_col': 'grip_price',
        'form_key': 'grip_option',
        'selection_keys': ('grip_name', 'grip_price'),
        'list_keys': ('grip_name', 'grip_price')
    },
    'batterybags': {
        'table': 'batterybags',
        'name_col': 'bag_name',
        'price_col': 'bag_price',
        'form_key': 'batterybag_option',
        'selection_keys': ('batterybag_name', 'batterybag_price'),
        'list_keys': ('bag_name', 'bag_price')
    },
    'frontplates': {
        'table': 'frontplate',
        'name_col': 'frontplate_name',
        'price_col': 'frontplate_price',
        'form_key': 'frontplate_option',
        'selection_keys': ('frontplate_name', 'frontplate_price'),
        'list_keys': ('frontplate_name', 'frontplate_price')
    }
}

def build_product_list(product_type):
    config = PRODUCT_CONFIGS[product_type]
    products = get_products_by_table(config['table'])
    product_list = []
    
    for product in products:
        item = {}
        for key_name in config['list_keys']:
            item[key_name] = product.get(config.get(f'{key_name}_col', key_name), '')
        
        # Add link if available
        link_col = f"{config['name_col'].replace('_name', '')}_link"
        if link_col in product:
            item['link'] = product.get(link_col, '')
            
        product_list.append(item)
    
    return product_list

def get_all_product_lists():
    return {
        'brakes': build_product_list('brakes'),
        'tires': build_product_list('tires'),
        'seats': build_product_list('seats'),
        'pegs': build_product_list('pegs'),
        'lights': build_product_list('lights'),
        'brakerotors': build_product_list('brakerotors'),
        'forks': build_product_list('forks'),
        'grips': build_product_list('grips'),
        'batterybags': build_product_list('batterybags'),
        'frontplates': build_product_list('frontplates')
    }

def get_preserved_selections(form):
    selections = {
        'brake_name': form.get('brake_name'),
        'brake_price': form.get('brake_price'),
        'tire_name': form.get('tire_name'),
        'tire_price': form.get('tire_price'),
        'seat_name': form.get('seat_name'),
        'seat_price': form.get('seat_price'),
        'peg_name': form.get('peg_name'),
        'peg_price': form.get('peg_price'),
        'light_name': form.get('light_name'),
        'light_price': form.get('light_price'),
        'brakerotor_name': form.get('brakerotor_name'),
        'brakerotor_price': form.get('brakerotor_price'),
        'fork_name': form.get('fork_name'),
        'fork_price': form.get('fork_price'),
        'grip_name': form.get('grip_name'),
        'grip_price': form.get('grip_price'),
        'batterybag_name': form.get('batterybag_name'),
        'batterybag_price': form.get('batterybag_price'),
        'frontplate_name': form.get('frontplate_name'),
        'frontplate_price': form.get('frontplate_price')
    }
    return selections

def handle_product_selection(product_type):
    config = PRODUCT_CONFIGS[product_type]
    option = request.form.get(config['form_key'])
    
    # Preserve core frame/battery/kit data
    frame_with_battery_kit = request.form.get('frame_with_battery_kit') or request.form.get('image') or ''
    core_data = {
        'image': frame_with_battery_kit or '',
        'frame_with_battery_kit': frame_with_battery_kit or '',
        'product_name': request.form.get('product_name') or '',
        'brand': request.form.get('brand') or '',
        'colour': request.form.get('colour') or '',
        'price': request.form.get('price') or '',
        'battery_name': request.form.get('battery_name') or '',
        'battery_price': request.form.get('battery_price') or '',
        'battery_voltage': request.form.get('battery_voltage') or '',
        'battery_bms': request.form.get('battery_bms') or '',
        'kit_name': request.form.get('kit_name') or '',
        'kit_price': request.form.get('kit_price') or '',
        'batteries': [],
        'kits': []
    }
    
    # Preserve editing state
    editing_build_index = request.form.get('editing_build_index')
    current_build_name = request.form.get('current_build_name')
    if editing_build_index is not None:
        core_data['editing_build_index'] = int(editing_build_index)
    if current_build_name:
        core_data['current_build_name'] = current_build_name
    
    # Get all product lists and preserved selections
    product_lists = get_all_product_lists()
    selections = get_preserved_selections(request.form)
    
    # Handle selection/deselection logic
    if option:
        products = get_products_by_table(config['table'])
        try:
            idx = int(option) - 1
            if 0 <= idx < len(products):
                name_key, price_key = config['selection_keys']
                previous_name = request.form.get(name_key)
                new_name = products[idx].get(config['name_col'])
                
                # Toggle selection if same item clicked
                if new_name == previous_name:
                    selections[name_key] = None
                    selections[price_key] = None
                else:
                    selections[name_key] = new_name
                    selections[price_key] = products[idx].get(config['price_col'])
        except Exception:
            pass
    
    # Merge all data for template
    template_data = {**core_data, **product_lists, **selections}
    return render_template('create-page2.html', **template_data)


@app.route('/')
def index():
    # Get frame data for showcase from database
    frames = get_all_frames()
    showcase_frames = []
    
    # Get frames at positions 0, 4, 7 (first, fifth, eighth)
    for idx, image_name in [(0, 'Frame1XX.png'), (4, 'Frame5XX.png'), (7, 'Frame8XX.png')]:
        if idx < len(frames):
            frame = frames[idx]
            showcase_frames.append({
                'product_name': frame.get('product_name', ''),
                'brand': frame.get('brand', ''),
                'colour': frame.get('colour', ''),
                'price': frame.get('product_price', ''),
                'image': f'ProductImages/{image_name}'
            })
    
    return render_template('index.html', showcase_frames=showcase_frames)


@app.route('/create-page2', methods=['GET'])
def create_page2():
    # Present frames to choose from; template keeps state via hidden inputs
    db_frames = get_all_frames()
    frames = []
    for i, frame in enumerate(db_frames):
        frames.append({
            'index': i + 1,
            'product_name': frame.get('product_name', ''),
            'brand': frame.get('brand', ''),
            'colour': frame.get('colour', ''),
            'price': frame.get('product_price', ''),
            'image': _normalise_frame_image(frame, i)
        })

    # include every optionalâ€‘product list so the template can render all selectors
    all_products = get_all_product_lists()

    return render_template('create-page2.html',
                           image='ProductImages/Frame1.png',  # Default to first frame image
                           product_name='',
                           brand='',
                           price='',
                           batteries=[],
                           kits=[],
                           frames=frames,
                           **all_products)


@app.route('/create-page.html')
def create_page_template():
    # Pass frame data from database to template for tooltips
    db_frames = get_all_frames()
    frames = []
    for frame in db_frames:
        frames.append({
            'product_name': frame.get('product_name', ''),
            'brand': frame.get('brand', ''),
            'colour': frame.get('colour', '').strip() if frame.get('colour') else '',
            'price': frame.get('product_price', '')
        })
    return render_template('create-page.html', frames=frames)


@app.route('/my-builds.html')
def my_builds():
    user_id = _get_current_user_id()
    user_email = _get_current_user_email()
    builds = _filter_builds_for_user(_load_saved_builds(), user_id, user_email) if user_id or user_email else []
    
    return render_template('my-builds.html', builds=builds)


@app.route('/auth/session', methods=['POST'])
def sync_auth_session():
    payload = request.get_json(silent=True) or {}
    previous_user = _get_session_auth_user() or {}
    previous_uid = str(previous_user.get('uid') or '').strip()
    previous_email = str(previous_user.get('email') or '').strip().lower()

    uid = str(payload.get('uid') or '').strip()
    email = str(payload.get('email') or '').strip().lower()
    display_name = str(payload.get('displayName') or '').strip()

    if uid or email:
        session['auth_user'] = {
            'uid': uid,
            'email': email,
            'display_name': display_name
        }
        session.modified = True
        return jsonify({
            'ok': True,
            'authenticated': True,
            'uid': uid,
            'email': email,
            'changed': uid != previous_uid or email != previous_email
        })

    session.pop('auth_user', None)
    session.modified = True
    return jsonify({
        'ok': True,
        'authenticated': False,
        'uid': '',
        'email': '',
        'changed': bool(previous_uid or previous_email)
    })


@app.route('/loadBuild/<int:build_index>', methods=['GET'])
def loadBuild(build_index):
    try:
        build, resolved_index, _ = _current_user_owns_build(build_index)
        if build is not None:
            
            # Prepare data for rendering on create-page2.html
            img = build['frame'].get('image', '')
            # convert empty / missing local files (and any legacy absolute URLs)
            # to a valid static-relative path.
            form_data = {
                'image': _normalise_image_path(img),
                'product_name': build['frame'].get('name', ''),
                'brand': build['frame'].get('brand', ''),
                    'colour': build['frame'].get('colour', '') or '',
                'price': build['frame'].get('price', ''),
                'battery_name': build['battery'].get('name', ''),
                'battery_price': build['battery'].get('price', ''),
                'kit_name': build['kit'].get('name', ''),
                'kit_price': build['kit'].get('price', ''),
                # include stored links so they persist
                'frame_link': build['frame'].get('link', ''),
                'battery_link': build['battery'].get('link', ''),
                'kit_link': build['kit'].get('link', '')
            }
            
            # Add extras
            extras_mapping = [
                ('brakes', 'brake_name', 'brake_price'),
                ('tires', 'tire_name', 'tire_price'),
                ('seat', 'seat_name', 'seat_price'),
                ('pegs', 'peg_name', 'peg_price'),
                ('lights', 'light_name', 'light_price'),
                ('brake_rotors', 'brakerotor_name', 'brakerotor_price'),
                ('fork', 'fork_name', 'fork_price'),
                ('grips', 'grip_name', 'grip_price'),
                ('battery_bag', 'batterybag_name', 'batterybag_price'),
                ('front_plate', 'frontplate_name', 'frontplate_price')
            ]
            
            for extra_key, name_field, price_field in extras_mapping:
                if extra_key in build.get('extras', {}):
                    form_data[name_field] = build['extras'][extra_key].get('name', '')
                    form_data[price_field] = build['extras'][extra_key].get('price', '')
            
            # Get available options for dropdowns
            allowed = []
            if build.get('battery') and build['battery'].get('name'):
                batt_v = _extract_voltage(build['battery']['name'])
                allowed = _allowed_kit_voltages(batt_v)

            kits = []
            all_kits = get_all_kits()
            for kit in all_kits:
                kit_name = kit.get('kit_name', '')
                kit_v = _extract_voltage(kit_name)
                if allowed and kit_v not in allowed:
                    continue
                kits.append({
                    'kit_name': kit_name,
                    'price': kit.get('price', '')
                })
            
            form_data['batteries'] = []
            form_data['kits'] = kits
            form_data['editing_build_index'] = resolved_index
            form_data['current_build_name'] = build.get('build_name', 'Unnamed Build')
            form_data['success_message'] = f"Loaded build: {build.get('build_name', 'Unnamed Build')}"
            
            # Include all dropdown data from database
            form_data['brakes'] = [{'brake_name': b.get('brake_name'), 'brake_price': b.get('brake_price')} for b in get_products_by_table('brakes')]
            form_data['tires'] = [{'tire_name': t.get('tire_name'), 'tire_price': t.get('tire_price'), 'tire_link': t.get('tire_link', '')} for t in get_products_by_table('tires')]
            form_data['seats'] = [{'seat_name': s.get('seat_name'), 'seat_price': s.get('seat_price'), 'seat_link': s.get('seat_link', '')} for s in get_products_by_table('seats')]
            form_data['pegs'] = [{'peg_name': p.get('peg_name'), 'peg_price': p.get('peg_price'), 'peg_link': p.get('peg_link', '')} for p in get_products_by_table('pegs')]
            form_data['lights'] = [{'light_name': l.get('light_name'), 'light_price': l.get('light_price'), 'light_link': l.get('light_link', '')} for l in get_products_by_table('lights')]
            form_data['brakerotors'] = [{'rotor_name': r.get('rotor_name'), 'rotor_price': r.get('rotor_price'), 'rotor_link': r.get('rotor_link', '')} for r in get_products_by_table('brakerotors')]
            form_data['forks'] = [{'fork_name': f.get('fork_name'), 'fork_price': f.get('fork_price'), 'fork_link': f.get('fork_link', '')} for f in get_products_by_table('forks')]
            form_data['grips'] = [{'grip_name': g.get('grip_name'), 'grip_price': g.get('grip_price'), 'grip_link': g.get('grip_link', '')} for g in get_products_by_table('grips')]
            form_data['batterybags'] = [{'bag_name': b.get('bag_name'), 'bag_price': b.get('bag_price'), 'bag_link': b.get('bag_link', '')} for b in get_products_by_table('batterybags')]
            form_data['frontplates'] = [{'plate_name': fp.get('frontplate_name'), 'plate_price': fp.get('frontplate_price'), 'plate_link': fp.get('plate_link', '')} for fp in get_products_by_table('frontplate')]
            
            return render_template('create-page2.html', **form_data)
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    
    return redirect('/my-builds.html')


@app.route('/updateBuild/<int:build_index>', methods=['POST'])
def updateBuild(build_index):
    import datetime

    if not _get_session_auth_user():
        form_data = request.form.to_dict()
        form_data['error_message'] = "Error: You must be logged in to update a saved build."
        return render_template('create-page2.html', **form_data)
    
    # Get the build name from the form
    build_name = request.form.get('build_name', 'Unnamed Build')
    
    # Validate build name
    name_validation = validate_build_name(build_name)
    if not name_validation['valid']:
        form_data = request.form.to_dict()
        form_data['error_message'] = f"Error: {name_validation['message']}"
        form_data['editing_build_index'] = build_index
        return render_template('create-page2.html', **form_data)
    
    # Sanitize build name
    build_name = sanitize_input(build_name)
    
    # Load existing builds
    existing_builds = _load_saved_builds()
    user_id = _get_current_user_id()
    user_email = _get_current_user_email()
    resolved_index = _resolve_owned_build_index(build_index, existing_builds, user_id, user_email)
    if resolved_index is None:
        return redirect('/my-builds.html')
    
    # Check for duplicate build name (excluding current build being updated)
    for i, build in enumerate(existing_builds):
        if (
            i != resolved_index and
            _build_owned_by_user(build, user_id, user_email) and
            build.get('build_name', '').lower() == build_name.lower()
        ):
            form_data = request.form.to_dict()
            form_data['error_message'] = f"Error: Build name '{build_name}' is already in use. Please choose a different name."
            form_data['editing_build_index'] = resolved_index
            return render_template('create-page2.html', **form_data)
    
    # Collect all build data from form
    build_data = {
        'build_name': build_name,
        'timestamp': datetime.datetime.now().isoformat(),
        'owner_id': user_id,
        'owner_email': user_email,
        'frame': {
            'name': request.form.get('product_name', ''),
            'brand': request.form.get('brand', ''),
            'colour': request.form.get('colour', ''),
            'price': request.form.get('price', ''),
            'image': request.form.get('image', ''),
            'link': ''
        },
        'battery': {
            'name': request.form.get('battery_name', ''),
            'price': request.form.get('battery_price', ''),
            'link': ''
        },
        'kit': {
            'name': request.form.get('kit_name', ''),
            'price': request.form.get('kit_price', ''),
            'link': ''
        },
        'extras': {}
    }

    # Populate link fields from database lookups
    frame_name = build_data['frame']['name']
    frame_colour, frame_link = resolve_frame_details(
        frame_name,
        build_data['frame']['colour'],
        build_data['frame'].get('link', '')
    )
    build_data['frame']['colour'] = frame_colour
    build_data['frame']['link'] = frame_link

    batt_name = build_data['battery']['name']
    build_data['battery']['link'] = resolve_battery_link(
        batt_name,
        build_data['battery'].get('link', '')
    )

    kit_name = build_data['kit']['name']
    build_data['kit']['link'] = resolve_kit_link(
        kit_name,
        build_data['kit'].get('link', '')
    )
    
    # Add all optional extras if they exist
    extras_list = [
        ('brake_name', 'brake_price', 'brakes', 'brake_link'),
        ('tire_name', 'tire_price', 'tires', 'tire_link'),
        ('seat_name', 'seat_price', 'seat', 'seat_link'),
        ('peg_name', 'peg_price', 'pegs', 'peg_link'),
        ('light_name', 'light_price', 'lights', 'light_link'),
        ('brakerotor_name', 'brakerotor_price', 'brake_rotors', 'rotor_link'),
        ('fork_name', 'fork_price', 'fork', 'fork_link'),
        ('grip_name', 'grip_price', 'grips', 'grip_link'),
        ('batterybag_name', 'batterybag_price', 'battery_bag', 'bag_link'),
        ('frontplate_name', 'frontplate_price', 'front_plate', 'plate_link')
    ]
    
    for name_key, price_key, label, link_col in extras_list:
        name_val = request.form.get(name_key, '')
        price_val = request.form.get(price_key, '')
        if name_val:
            link_val = resolve_extra_link(label, name_val)
            build_data['extras'][label] = {'name': name_val, 'price': price_val, 'link': link_val}
    
    # Update build in JSON file
    if 0 <= resolved_index < len(existing_builds):
        existing_builds[resolved_index] = build_data
        _write_saved_builds(existing_builds)
    
    # Return to the same page with success message
    form_data = request.form.to_dict()
    form_data['success_message'] = f"'{build_name}' updated successfully"
    form_data['current_build_name'] = build_name
    return render_template('create-page2.html', **form_data)


@app.route('/deleteBuild/<int:build_index>', methods=['POST'])
def deleteBuild(build_index):
    build, resolved_index, builds = _current_user_owns_build(build_index)
    if build is not None and resolved_index is not None:
        builds.pop(resolved_index)
        _write_saved_builds(builds)
    
    return redirect('/my-builds.html')


@app.route('/renameBuild/<int:build_index>', methods=['POST'])
def renameBuild(build_index):
    new_name = request.form.get('new_name', '').strip()
    
    if not new_name:
        return redirect('/my-builds.html')

    builds = _load_saved_builds()
    user_id = _get_current_user_id()
    user_email = _get_current_user_email()
    resolved_index = _resolve_owned_build_index(build_index, builds, user_id, user_email)
    if resolved_index is None:
        return redirect('/my-builds.html')

    for i, build in enumerate(builds):
        if (
            i != resolved_index and
            _build_owned_by_user(build, user_id, user_email) and
            build.get('build_name', '').lower() == new_name.lower()
        ):
            return redirect('/my-builds.html')

    builds[resolved_index]['build_name'] = new_name
    _write_saved_builds(builds)
    
    return redirect('/my-builds.html')


@app.route('/addBuildToCart/<int:build_index>', methods=['POST'])
def addBuildToCart(build_index):
    force_add = request.form.get('force_add', 'false') == 'true'

    try:
        build, _, _ = _current_user_owns_build(build_index)
        if build is not None:
            build_name = build.get('build_name', 'Unnamed Build')
            
            # Check if build already exists in cart (unless force_add is true)
            if not force_add:
                cart = session.get('cart', [])
                for item in cart:
                    if item.get('build_name', '').lower() == build_name.lower():
                        return redirect(f'/my-builds.html?duplicate={build_index}')
            
            # Convert saved build to cart format
            # Lookup missing links from database if not stored
            frame_colour, frame_link = resolve_frame_details(
                build['frame'].get('name', ''),
                build['frame'].get('colour', ''),
                build['frame'].get('link', '')
            )

            batt_link = resolve_battery_link(
                build['battery'].get('name', ''),
                build['battery'].get('link', '')
            )

            kit_link = resolve_kit_link(
                build['kit'].get('name', ''),
                build['kit'].get('link', '')
            )

            cart_item = {
                'build_name': build_name,
                'frame': {
                    'name': build['frame'].get('name', ''),
                    'brand': build['frame'].get('brand', ''),
                    'colour': frame_colour,
                    'price': build['frame'].get('price', ''),
                    'image': build['frame'].get('image', ''),
                    'link': frame_link
                },
                'battery': {
                    'name': build['battery'].get('name', ''),
                    'price': build['battery'].get('price', ''),
                    'link': batt_link
                },
                'kit': {
                    'name': build['kit'].get('name', ''),
                    'price': build['kit'].get('price', ''),
                    'link': kit_link
                },
                'extras': {}
            }
            
            # Add extras from saved build (and lookup missing links)
            if 'extras' in build:
                for extra_key, extra_data in build['extras'].items():
                    name_val = extra_data.get('name', '')
                    link_val = extra_data.get('link', '')
                    # if no link stored, try resolve via database
                    if not link_val and name_val:
                        link_val = resolve_extra_link(extra_key, name_val)
                    cart_item['extras'][extra_key] = {
                        'name': extra_data.get('name', ''),
                        'price': extra_data.get('price', ''),
                        'link': link_val
                    }
            
            # Add to session cart
            if 'cart' not in session:
                session['cart'] = []
            
            session['cart'].append(cart_item)
            session.modified = True
    
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    
    # Redirect to shopping cart
    return redirect('/shopping-cart.html')


@app.route('/login-page.html')
def login_page():
    return render_template('login-page.html')

@app.route('/reset-password.html')
def reset_password():
    return render_template('reset-password.html')

@app.route('/test-email.html')
def test_email():
    return render_template('test-email.html')


@app.route('/contact.html')
def contact_page():
    return render_template('contact.html')


@app.route('/checkout.html')
def checkout():
    cart_items = session.get('cart', [])
    total_price = calculate_cart_total(cart_items)
    
    return render_template('checkout.html', cart_items=cart_items, total_price=total_price)


@app.route('/completeCheckout', methods=['POST'])
def completeCheckout():
    session['cart'] = []
    session.modified = True
    return render_template('shopping-cart.html', 
                         cart_items=[], 
                         total_price=0,
                         success_message='Order completed! Your cart has been cleared.')


@app.route('/shopping-cart.html')
def shopping_cart():
    cart_items = session.get('cart', [])
    total_price = calculate_cart_total(cart_items)
    
    return render_template('shopping-cart.html', cart_items=cart_items, total_price=total_price)


@app.route('/addToCart', methods=['POST'])
def addToCart():
    # Get build name from form
    build_name = request.form.get('build_name', 'Unnamed Build')
    frame_name = request.form.get('product_name', '')
    
    frame_colour = request.form.get('colour', '')
    frame_colour, frame_link = resolve_frame_details(frame_name, frame_colour)
    
    battery_name = request.form.get('battery_name', '')
    battery_link = resolve_battery_link(battery_name)
    
    kit_name = request.form.get('kit_name', '')
    kit_link = resolve_kit_link(kit_name)
    
    # Get all build data from form
    build_data = {
        'build_name': build_name,
        'frame': {
            'name': request.form.get('product_name', ''),
            'brand': request.form.get('brand', ''),
            'colour': frame_colour,
            'price': request.form.get('price', ''),
            'image': request.form.get('image', ''),
            'link': frame_link
        },
        'battery': {
            'name': battery_name,
            'price': request.form.get('battery_price', ''),
            'link': battery_link
        },
        'kit': {
            'name': kit_name,
            'price': request.form.get('kit_price', ''),
            'link': kit_link
        },
        'extras': {}
    }
    
    # Add all optional extras with their links from database
    extras_list = [
        ('brake_name', 'brake_price', 'Brakes', 'brakes', 'brake_name', 'brake_link'),
        ('tire_name', 'tire_price', 'Tires', 'tires', 'tire_name', 'tire_link'),
        ('seat_name', 'seat_price', 'Seat', 'seats', 'seat_name', 'seat_link'),
        ('peg_name', 'peg_price', 'Pegs', 'pegs', 'peg_name', 'peg_link'),
        ('light_name', 'light_price', 'Lights', 'lights', 'light_name', 'light_link'),
        ('brakerotor_name', 'brakerotor_price', 'Brake Rotors', 'brakerotors', 'rotor_name', 'rotor_link'),
        ('fork_name', 'fork_price', 'Fork', 'forks', 'fork_name', 'fork_link'),
        ('grip_name', 'grip_price', 'Grips', 'grips', 'grip_name', 'grip_link'),
        ('batterybag_name', 'batterybag_price', 'Battery Bag', 'batterybags', 'bag_name', 'bag_link'),
        ('frontplate_name', 'frontplate_price', 'Front Plate', 'frontplate', 'frontplate_name', 'plate_link')
    ]
    
    for name_key, price_key, label, table, db_name_col, db_link_col in extras_list:
        name_val = request.form.get(name_key, '')
        price_val = request.form.get(price_key, '')
        if name_val:
            link_val = ''
            products = get_products_by_table(table)
            for product in products:
                if product.get(db_name_col) == name_val:
                    link_val = product.get(db_link_col, '')
                    break
            build_data['extras'][label] = {'name': name_val, 'price': price_val, 'link': link_val}
    
    # Add to session cart
    if 'cart' not in session:
        session['cart'] = []
    
    session['cart'].append(build_data)
    session.modified = True
    
    # Return to the same page with success message
    form_data = request.form.to_dict()
    form_data['success_message'] = 'Build added to cart!'
    form_data['current_build_name'] = build_name
    return render_template('create-page2.html', **form_data)


@app.route('/removeFromCart/<int:index>', methods=['POST'])
def removeFromCart(index):
    cart = session.get('cart', [])
    if 0 <= index < len(cart):
        cart.pop(index)
        session['cart'] = cart
        session.modified = True
    return redirect('/shopping-cart.html')


@app.route('/clearCart', methods=['POST'])
def clearCart():
    session['cart'] = []
    session.modified = True
    return redirect('/shopping-cart.html')


@app.route('/saveBuild', methods=['POST'])
def saveBuild():
    import datetime
    
    # Get the build name from the form
    build_name = request.form.get('build_name', 'Unnamed Build')
    
    # Validate build name
    name_validation = validate_build_name(build_name)
    if not name_validation['valid']:
        form_data = request.form.to_dict()
        form_data['error_message'] = f"Error: {name_validation['message']}"
        return render_template('create-page2.html', **form_data)
    
    # Sanitize build name
    build_name = sanitize_input(build_name)
    
    # Check for duplicate build name
    if not _get_session_auth_user():
        form_data = request.form.to_dict()
        form_data['error_message'] = "Error: You must be logged in to save a build."
        return render_template('create-page2.html', **form_data)

    existing_builds = _load_saved_builds()
    user_id = _get_current_user_id()
    user_email = _get_current_user_email()
    
    # Check if build name already exists
    for build in existing_builds:
        if (
            _build_owned_by_user(build, user_id, user_email) and
            build.get('build_name', '').lower() == build_name.lower()
        ):
            form_data = request.form.to_dict()
            form_data['error_message'] = f"Error: Build name '{build_name}' is already in use. Please choose a different name."
            return render_template('create-page2.html', **form_data)
    
    # Collect all build data from form
    build_data = {
        'build_name': build_name,
        'timestamp': datetime.datetime.now().isoformat(),
        'owner_id': user_id,
        'owner_email': user_email,
        'frame': {
            'name': request.form.get('product_name', ''),
            'brand': request.form.get('brand', ''),
            'colour': request.form.get('colour', ''),
            'price': request.form.get('price', ''),
            'image': request.form.get('image', ''),
            'link': ''
        },
        'battery': {
            'name': request.form.get('battery_name', ''),
            'price': request.form.get('battery_price', ''),
            'link': ''
        },
        'kit': {
            'name': request.form.get('kit_name', ''),
            'price': request.form.get('kit_price', ''),
            'link': ''
        },
        'extras': {}
    }

    # Automatically resolve purchase links using the database
    frame_name = build_data['frame']['name']
    frame_colour, frame_link = resolve_frame_details(
        frame_name,
        build_data['frame']['colour'],
        build_data['frame'].get('link', '')
    )
    build_data['frame']['colour'] = frame_colour
    build_data['frame']['link'] = frame_link

    batt_name = build_data['battery']['name']
    build_data['battery']['link'] = resolve_battery_link(
        batt_name,
        build_data['battery'].get('link', '')
    )
    
    kit_name = build_data['kit']['name']
    build_data['kit']['link'] = resolve_kit_link(
        kit_name,
        build_data['kit'].get('link', '')
    )
    
    # Add all optional extras if they exist
    extras_list = [
        ('brake_name', 'brake_price', 'brakes', 'brake_link'),
        ('tire_name', 'tire_price', 'tires', 'tire_link'),
        ('seat_name', 'seat_price', 'seat', 'seat_link'),
        ('peg_name', 'peg_price', 'pegs', 'peg_link'),
        ('light_name', 'light_price', 'lights', 'light_link'),
        ('brakerotor_name', 'brakerotor_price', 'brake_rotors', 'rotor_link'),
        ('fork_name', 'fork_price', 'fork', 'fork_link'),
        ('grip_name', 'grip_price', 'grips', 'grip_link'),
        ('batterybag_name', 'batterybag_price', 'battery_bag', 'bag_link'),
        ('frontplate_name', 'frontplate_price', 'front_plate', 'plate_link')
    ]
    
    for name_key, price_key, label, link_col in extras_list:
        name_val = request.form.get(name_key, '')
        price_val = request.form.get(price_key, '')
        if name_val:
            link_val = resolve_extra_link(label, name_val)
            build_data['extras'][label] = {'name': name_val, 'price': price_val, 'link': link_val}
    
    # Save to JSON file
    existing_builds.append(build_data)
    _write_saved_builds(existing_builds)
    
    # Return to the same page with success message
    form_data = request.form.to_dict()
    form_data['success_message'] = f"'{build_name}' saved to builds"
    form_data['current_build_name'] = build_name
    return render_template('create-page2.html', **form_data)


@app.route('/index.html')
def index_html():
    # Keep /index.html and / behavior identical.
    return index()


@app.route('/submitFrame', methods=['POST'])
def submitFrame():
    option = request.form.get('option')
    if not option:
        return redirect('/create-page2')

    frame_index = int(option.replace('frame', '')) - 1
    all_frames = get_all_frames()
    
    if frame_index >= len(all_frames):
        return redirect('/create-page2')
    
    frame = all_frames[frame_index]
    product_name = frame.get('product_name', '')
    brand = frame.get('brand', '')
    colour = frame.get('colour', '')
    price = frame.get('product_price', '')
    # normalise the DB value so we never pass an empty or invalid string
    image = _normalise_frame_image(frame, frame_index)

    # Build batteries list for selection
    all_batteries = get_all_batteries()
    batteries = []
    for i, battery in enumerate(all_batteries):
        batteries.append({
            'ID': i + 1,
            'name': battery.get('name', ''),
            'price': battery.get('price', '')
        })

    # add other product lists so the "add extras" section is available immediately
    all_products = get_all_product_lists()

    return render_template('create-page2.html',
                           image=image,
                           frame_with_battery='',
                           frame_with_battery_kit='',
                           product_name=product_name,
                           brand=brand,
                           colour=colour,
                           price=price,
                           batteries=batteries,
                           kits=[],
                           **all_products)


@app.route('/submitBattery', methods=['POST'])
def submitBattery():
    option = request.form.get('option')
    if not option:
        return redirect('/create-page2')
    
    try:
        battery_index = int(option.replace('battery', '')) - 1
    except Exception:
        battery_index = int(option) - 1

    all_batteries = get_all_batteries()
    if battery_index >= len(all_batteries):
        return redirect('/create-page2')
    
    battery = all_batteries[battery_index]
    battery_name = battery.get('name', '')
    battery_price = battery.get('price', '')
    battery_voltage = battery.get('voltage', '')
    battery_bms = battery.get('bms_rating', '')

    # Preserve frame data passed as hidden fields
    product_name = request.form.get('product_name') or ''
    brand = request.form.get('brand') or ''
    colour = request.form.get('colour') or ''
    frame_price = request.form.get('price') or ''

    # compute the â€œbatteryâ€ and â€œbattery+kitâ€ images using the helper;
    # helper already ignores URLs and only returns the candidate if the
    # file actually exists.
    image = _normalise_image_path(request.form.get('image') or '')
    frame_with_battery = _overlay_image(image, 1)
    image = frame_with_battery
    frame_with_battery_kit = _overlay_image(frame_with_battery, 1)

    # Build kits list filtered by battery voltage
    battery_voltage = battery.get('voltage', '')
    batt_v = _extract_voltage(battery_voltage)
    allowed = _allowed_kit_voltages(batt_v)

    all_kits = get_all_kits()
    kits = []
    for i, kit in enumerate(all_kits):
        kit_name = kit.get('kit_name', '')
        kit_v = _extract_voltage(kit_name)
        if allowed and kit_v not in allowed:
            continue
        kits.append({
            'id': i + 1,
            'kit_name': kit_name,
            'price': kit.get('price', '')
        })

    # again supply full product lists for the extras section
    all_products = get_all_product_lists()

    return render_template('create-page2.html',
                           image=image,
                           frame_with_battery=frame_with_battery,
                           frame_with_battery_kit=frame_with_battery_kit,
                           product_name=product_name,
                           brand=brand,
                           colour=colour,
                           price=frame_price,
                           battery_name=battery_name,
                           battery_price=battery_price,
                           battery_voltage=battery_voltage,
                           battery_bms=battery_bms,
                           battery_index=battery_index + 1,
                           batteries=[],
                           kits=kits,
                           **all_products)


@app.route('/submitKit', methods=['POST'])
def submitKit():
    option = request.form.get('option')
    if not option:
        return redirect('/create-page2')

    kit_index = int(option.replace('kit', '')) - 1
    all_kits = get_all_kits()
    
    if kit_index >= len(all_kits):
        return redirect('/create-page2')
    
    kit = all_kits[kit_index]
    kit_name = kit.get('kit_name', '')
    kit_price = kit.get('price', '')

    # Preserve hidden frame/battery data
    frame_with_battery = request.form.get('frame_with_battery_kit') or ''
    product_name = request.form.get('product_name') or ''
    brand = request.form.get('brand') or ''
    colour = request.form.get('colour') or ''
    frame_price = request.form.get('price') or ''
    battery_name = request.form.get('battery_name') or ''
    battery_price = request.form.get('battery_price') or ''
    battery_voltage = request.form.get('battery_voltage') or ''
    battery_bms = request.form.get('battery_bms') or ''

    # Derive a frame-with-battery+kit image
    image = _normalise_image_path(request.form.get('image') or '')
    frame_with_battery_kit_image = _overlay_image(image, 1)
    image = frame_with_battery_kit_image

    # Get products from database for optional extras sections
    brakes = [{'brake_name': b.get('brake_name'), 'brake_price': b.get('brake_price')} for b in get_products_by_table('brakes')]
    tires = [{'tire_name': t.get('tire_name'), 'tire_price': t.get('tire_price'), 'tire_link': t.get('tire_link', '')} for t in get_products_by_table('tires')]
    seats = [{'seat_name': s.get('seat_name'), 'seat_price': s.get('seat_price'), 'seat_link': s.get('seat_link', '')} for s in get_products_by_table('seats')]
    pegs = [{'peg_name': p.get('peg_name'), 'peg_price': p.get('peg_price'), 'peg_link': p.get('peg_link', '')} for p in get_products_by_table('pegs')]
    lights = [{'light_name': l.get('light_name'), 'light_price': l.get('light_price'), 'light_link': l.get('light_link', '')} for l in get_products_by_table('lights')]
    brakerotors = [{'rotor_name': r.get('rotor_name'), 'rotor_price': r.get('rotor_price'), 'rotor_link': r.get('rotor_link', '')} for r in get_products_by_table('brakerotors')]
    forks = [{'fork_name': f.get('fork_name'), 'fork_price': f.get('fork_price'), 'fork_link': f.get('fork_link', '')} for f in get_products_by_table('forks')]
    grips = [{'grip_name': g.get('grip_name'), 'grip_price': g.get('grip_price'), 'grip_link': g.get('grip_link', '')} for g in get_products_by_table('grips')]
    batterybags = [{'bag_name': b.get('bag_name'), 'bag_price': b.get('bag_price'), 'bag_link': b.get('bag_link', '')} for b in get_products_by_table('batterybags')]
    frontplates = [{'plate_name': fp.get('frontplate_name'), 'plate_price': fp.get('frontplate_price'), 'plate_link': fp.get('plate_link', '')} for fp in get_products_by_table('frontplate')]

    return render_template('create-page2.html',
                           image=image,
                           frame_with_battery=frame_with_battery,
                           frame_with_battery_kit=frame_with_battery_kit_image,
                           kit_name=kit_name,
                           kit_price=kit_price,
                           product_name=product_name,
                           brand=brand,
                           colour=colour,
                           price=frame_price,
                           battery_name=battery_name,
                           battery_price=battery_price,
                           battery_voltage=battery_voltage,
                           battery_bms=battery_bms,
                           kits=[],
                           batteries=[],
                           brakes=brakes,
                           tires=tires,
                           seats=seats,
                           pegs=pegs,
                           lights=lights,
                           brakerotors=brakerotors,
                           forks=forks,
                           grips=grips,
                           batterybags=batterybags,
                           frontplates=frontplates)


@app.route('/submitBrakes', methods=['POST'])
def submitBrakes():
    return handle_product_selection('brakes')

@app.route('/submitTires', methods=['POST'])
def submitTires():
    return handle_product_selection('tires')

@app.route('/submitBrakeRotors', methods=['POST'])
def submitBrakeRotors():
    return handle_product_selection('brakerotors')

@app.route('/submitForks', methods=['POST'])
def submitForks():
    return handle_product_selection('forks')

@app.route('/submitSeats', methods=['POST'])
def submitSeats():
    return handle_product_selection('seats')

@app.route('/submitPegs', methods=['POST'])
def submitPegs():
    return handle_product_selection('pegs')

@app.route('/submitLights', methods=['POST'])
def submitLights():
    return handle_product_selection('lights')

@app.route('/submitGrips', methods=['POST'])
def submitGrips():
    return handle_product_selection('grips')

@app.route('/submitBatteryBags', methods=['POST'])
def submitBatteryBags():
    return handle_product_selection('batterybags')

@app.route('/submitFrontPlate', methods=['POST'])
def submitFrontPlate():
    return handle_product_selection('frontplates')


@app.route('/api/search', methods=['GET'])
def search_api():
    query = request.args.get('q', '')
    category = request.args.get('category', 'frames')
    
    # Validate search query
    validation = validate_search_query(query)
    if not validation['valid']:
        return jsonify({'error': validation['message']}), 400
    
    sanitized_query = validation['sanitized']
    
    # Get products from database based on category
    if category == 'frames':
        products = get_all_frames()
        search_fields = ['product_name', 'brand', 'colour']
    elif category == 'batteries':
        products = get_all_batteries()
        search_fields = ['name', 'voltage', 'ID']
    elif category == 'kits':
        products = get_all_kits()
        search_fields = ['kit_name', 'motor_power', 'voltage']
    else:
        return jsonify({'error': 'Invalid category'}), 400
    
    # Apply search algorithm
    results = search_products(products, sanitized_query, search_fields)
    
    return jsonify({
        'query': sanitized_query,
        'category': category,
        'count': len(results),
        'results': results
    })


@app.route('/api/filter', methods=['GET'])
def filter_api():
    category = request.args.get('category', 'frames')
    min_price = request.args.get('min_price', type=float)
    max_price = request.args.get('max_price', type=float)
    sort_by = request.args.get('sort_by', 'price')
    order = request.args.get('order', 'asc')
    
    # Get products from database
    if category == 'frames':
        products = get_all_frames()
        price_field = 'product_price'
    elif category == 'batteries':
        products = get_all_batteries()
        price_field = 'price'
    elif category == 'kits':
        products = get_all_kits()
        price_field = 'price'
    else:
        return jsonify({'error': 'Invalid category'}), 400
    
    # Apply filter algorithm
    filtered = filter_by_price_range(products, min_price, max_price, price_field)
    
    # Apply sort algorithm
    reverse = order == 'desc'
    sorted_products = sort_products(filtered, sort_by=sort_by, reverse=reverse, price_field=price_field)
    
    return jsonify({
        'category': category,
        'filters': {
            'min_price': min_price,
            'max_price': max_price,
            'sort_by': sort_by,
            'order': order
        },
        'count': len(sorted_products),
        'results': sorted_products
    })


@app.route('/api/compatibility', methods=['POST'])
def check_compatibility():
    data = request.json
    battery_id = data.get('battery_id')
    kit_id = data.get('kit_id')
    
    if not battery_id or not kit_id:
        return jsonify({'error': 'Battery and kit IDs required'}), 400
    
    # Get battery and kit from database
    battery = get_battery_by_id(battery_id)
    kit = get_kit_by_id(kit_id)
    
    if not battery or not kit:
        return jsonify({'error': 'Battery or kit not found'}), 404
    
    # Run compatibility algorithm
    result = check_battery_kit_compatibility(battery, kit)
    
    return jsonify({
        'battery': {
            'id': battery_id,
            'name': battery.get('name'),
            'voltage': battery.get('voltage')
        },
        'kit': {
            'id': kit_id,
            'name': kit.get('kit_name'),
            'voltage': kit.get('voltage')
        },
        'compatibility': result
    })


@app.route('/api/recommend', methods=['POST'])
def recommend_kits():
    data = request.json
    battery_id = data.get('battery_id')
    
    if not battery_id:
        return jsonify({'error': 'Battery ID required'}), 400
    
    battery = get_battery_by_id(battery_id)
    
    if not battery:
        return jsonify({'error': 'Battery not found'}), 404
    
    kits = get_all_kits()
    
    # Run recommendation algorithm
    recommended = recommend_compatible_kits(battery, kits)
    
    return jsonify({
        'battery': {
            'id': battery_id,
            'name': battery.get('name'),
            'voltage': battery.get('voltage')
        },
        'recommended_kits': recommended,
        'count': len(recommended)
    })


@app.route('/api/calculate-price', methods=['POST'])
def calculate_price_api():
    data = request.json
    
    result = calculate_build_price(
        frame_price=data.get('frame_price', '0'),
        battery_price=data.get('battery_price', '0'),
        kit_price=data.get('kit_price', '0'),
        extras_prices=data.get('extras_prices', [])
    )
    
    return jsonify(result)


if __name__ == '__main__':
    app.run(debug=True, port=8000)
