import os
import json
import pandas as pd
from flask import Flask, render_template, request, redirect, session, jsonify
from database import get_db_connection
from algorithms import (
    search_products, filter_by_price_range, sort_products,
    check_battery_kit_compatibility, calculate_build_price,
    validate_product_data, recommend_compatible_kits
)
from validation import (
    validate_build_name, sanitize_input, validate_price,
    validate_form_data, validate_search_query
)
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'your-secret-key-change-this-in-production')

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Temporary: Keep CSV loading for backwards compatibility during transition
# TODO: Remove these and use database queries throughout
DF_FRAMES = pd.read_csv(os.path.join(BASE_DIR, 'frames.csv'))
DF_BATTERIES = pd.read_csv(os.path.join(BASE_DIR, 'batteries.csv'))
DF_KITS = pd.read_csv(os.path.join(BASE_DIR, 'kits.csv'))
DF_BRAKES = pd.read_csv(os.path.join(BASE_DIR, 'brakes.csv'))
DF_TORQUE_ARMS = pd.read_csv(os.path.join(BASE_DIR, '..', 'torquearms.csv'))
DF_TIRES = pd.read_csv(os.path.join(BASE_DIR, 'tires.csv'))
DF_SURRONTHROTTLE = pd.read_csv(os.path.join(BASE_DIR, 'surronthrottle.csv'))
DF_SEATS = pd.read_csv(os.path.join(BASE_DIR, 'seats.csv'))
DF_PEGS = pd.read_csv(os.path.join(BASE_DIR, 'pegs.csv'))
DF_LIGHTS = pd.read_csv(os.path.join(BASE_DIR, 'lights.csv'))
DF_BRAKEROTORS = pd.read_csv(os.path.join(BASE_DIR, 'brakerotors.csv'))
DF_FORKS = pd.read_csv(os.path.join(BASE_DIR, 'forks.csv'))
DF_GRIPS = pd.read_csv(os.path.join(BASE_DIR, 'grips.csv'))
DF_BATTERYBAGS = pd.read_csv(os.path.join(BASE_DIR, 'batterybags.csv'))
DF_FRONTPLATE = pd.read_csv(os.path.join(BASE_DIR, 'frontplate.csv'))

# Helper functions for database queries (for gradual migration)
def get_all_frames():
    """Get all frames from database"""
    conn = get_db_connection()
    frames = conn.execute('SELECT * FROM frames').fetchall()
    conn.close()
    return [dict(row) for row in frames]

def get_frame_by_id(frame_id):
    """Get a specific frame by ID"""
    conn = get_db_connection()
    frame = conn.execute('SELECT * FROM frames WHERE id = ?', (frame_id,)).fetchone()
    conn.close()
    return dict(frame) if frame else None

def get_all_batteries():
    """Get all batteries from database"""
    conn = get_db_connection()
    batteries = conn.execute('SELECT * FROM batteries').fetchall()
    conn.close()
    return [dict(row) for row in batteries]

def get_all_kits():
    """Get all kits from database"""
    conn = get_db_connection()
    kits = conn.execute('SELECT * FROM kits').fetchall()
    conn.close()
    return [dict(row) for row in kits]

def get_products_by_table(table_name):
    """Generic function to get all products from any table"""
    conn = get_db_connection()
    products = conn.execute(f'SELECT * FROM {table_name}').fetchall()
    conn.close()
    return [dict(row) for row in products]

# Product configuration for all optional extras
PRODUCT_CONFIGS = {
    'torque_arms': {
        'df': 'DF_TORQUE_ARMS',
        'name_col': 'torque_arm_name',
        'price_col': 'torque_arm_price',
        'link_col': 'torque_arm_link',
        'form_key': 'torque_arm_option',
        'selection_keys': ('torque_arm_name', 'torque_arm_price'),
        'list_keys': ('name', 'price', 'link')
    },
    'brakes': {
        'df': 'DF_BRAKES',
        'name_col': 'brake_name',
        'price_col': 'brake_price',
        'form_key': 'brake_option',
        'selection_keys': ('brake_name', 'brake_price'),
        'list_keys': ('brake_name', 'brake_price')
    },
    'tires': {
        'df': 'DF_TIRES',
        'name_col': 'tire_name',
        'price_col': 'tire_price',
        'form_key': 'tire_option',
        'selection_keys': ('tire_name', 'tire_price'),
        'list_keys': ('tire_name', 'tire_price')
    },
    'surronthrottles': {
        'df': 'DF_SURRONTHROTTLE',
        'name_col': 'throttle_name',
        'price_col': 'throttle_price',
        'form_key': 'surronthrottle_option',
        'selection_keys': ('surronthrottle_name', 'surronthrottle_price'),
        'list_keys': ('throttle_name', 'throttle_price')
    },
    'seats': {
        'df': 'DF_SEATS',
        'name_col': 'seat_name',
        'price_col': 'seat_price',
        'form_key': 'seat_option',
        'selection_keys': ('seat_name', 'seat_price'),
        'list_keys': ('seat_name', 'seat_price')
    },
    'pegs': {
        'df': 'DF_PEGS',
        'name_col': 'peg_name',
        'price_col': 'peg_price',
        'form_key': 'peg_option',
        'selection_keys': ('peg_name', 'peg_price'),
        'list_keys': ('peg_name', 'peg_price')
    },
    'lights': {
        'df': 'DF_LIGHTS',
        'name_col': 'light_name',
        'price_col': 'light_price',
        'form_key': 'light_option',
        'selection_keys': ('light_name', 'light_price'),
        'list_keys': ('light_name', 'light_price')
    },
    'brakerotors': {
        'df': 'DF_BRAKEROTORS',
        'name_col': 'rotor_name',
        'price_col': 'rotor_price',
        'form_key': 'brakerotor_option',
        'selection_keys': ('brakerotor_name', 'brakerotor_price'),
        'list_keys': ('rotor_name', 'rotor_price')
    },
    'forks': {
        'df': 'DF_FORKS',
        'name_col': 'fork_name',
        'price_col': 'fork_price',
        'form_key': 'fork_option',
        'selection_keys': ('fork_name', 'fork_price'),
        'list_keys': ('fork_name', 'fork_price')
    },
    'grips': {
        'df': 'DF_GRIPS',
        'name_col': 'grip_name',
        'price_col': 'grip_price',
        'form_key': 'grip_option',
        'selection_keys': ('grip_name', 'grip_price'),
        'list_keys': ('grip_name', 'grip_price')
    },
    'batterybags': {
        'df': 'DF_BATTERYBAGS',
        'name_col': 'bag_name',
        'price_col': 'bag_price',
        'form_key': 'batterybag_option',
        'selection_keys': ('batterybag_name', 'batterybag_price'),
        'list_keys': ('bag_name', 'bag_price')
    },
    'frontplates': {
        'df': 'DF_FRONTPLATE',
        'name_col': 'plate_name',
        'price_col': 'plate_price',
        'form_key': 'frontplate_option',
        'selection_keys': ('frontplate_name', 'frontplate_price'),
        'list_keys': ('plate_name', 'plate_price')
    }
}

def build_product_list(product_type):
    """Build a product list for the given product type."""
    config = PRODUCT_CONFIGS[product_type]
    df = globals()[config['df']]
    product_list = []
    
    for i in range(len(df)):
        item = {}
        for key_name, col_name in zip(config['list_keys'], [config['name_col'], config['price_col']]):
            item[key_name] = df.loc[i, col_name]
        
        # Add link if available
        link_col = config.get('link_col')
        if link_col and link_col in df.columns:
            item['link'] = df.loc[i, link_col]
            
        product_list.append(item)
    
    return product_list

def get_all_product_lists():
    """Build all product lists for template rendering."""
    return {
        'brakes': build_product_list('brakes'),
        'torque_arms': build_product_list('torque_arms'),
        'tires': build_product_list('tires'),
        'surronthrottles': build_product_list('surronthrottles'),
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
    """Extract all preserved product selections from form data."""
    selections = {
        'brake_name': form.get('brake_name'),
        'brake_price': form.get('brake_price'),
        'torque_arm_name': form.get('torque_arm_name'),
        'torque_arm_price': form.get('torque_arm_price'),
        'tire_name': form.get('tire_name'),
        'tire_price': form.get('tire_price'),
        'surronthrottle_name': form.get('surronthrottle_name'),
        'surronthrottle_price': form.get('surronthrottle_price'),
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
    """Generic handler for product selection submissions."""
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
        df = globals()[config['df']]
        try:
            idx = int(option) - 1
            if 0 <= idx < len(df):
                name_key, price_key = config['selection_keys']
                previous_name = request.form.get(name_key)
                new_name = df.loc[idx, config['name_col']]
                
                # Toggle selection if same item clicked
                if new_name == previous_name:
                    selections[name_key] = None
                    selections[price_key] = None
                else:
                    selections[name_key] = new_name
                    selections[price_key] = df.loc[idx, config['price_col']]
        except Exception:
            pass
    
    # Merge all data for template
    template_data = {**core_data, **product_lists, **selections}
    return render_template('create-page2.html', **template_data)


@app.route('/')
def index():
    # Get frame data for showcase (frames 1, 5, 8 = IDs 1, 5, 8)
    frames = get_all_frames()
    showcase_frames = []
    
    # Get frames at positions 0, 4, 7 (first, fifth, eighth)
    for idx, image_name in [(0, 'Frame1XX.png'), (4, 'Frame5XX.png'), (7, 'Frame8XX.png')]:
        if idx < len(frames):
            frame = frames[idx]
            showcase_frames.append({
                'product_name': frame['product_name'],
                'brand': frame['brand'],
                'colour': frame['colour'],
                'price': frame['product_price'],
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
            'product_name': frame['product_name'],
            'brand': frame['brand'],
            'colour': frame.get('colour', ''),
            'price': frame.get('product_price', ''),
            # Prefer the frame-only image (FrameN.png) as the default
            'image': frame.get('image', f"ProductImages/Frame{i+1}.png")
        })

    return render_template('create-page2.html',
                           image='',
                           product_name='',
                           brand='',
                           price='',
                           batteries=[],
                           kits=[],
                           frames=frames)


# Additional GET routes to match the static-like links in templates
@app.route('/create-page.html')
def create_page_template():
    # Pass frame data to template for tooltips
    db_frames = get_all_frames()
    frames = []
    for frame in db_frames:
        frames.append({
            'product_name': frame['product_name'],
            'brand': frame['brand'],
            'colour': frame.get('colour', '').strip() if frame.get('colour') else '',
            'price': frame.get('product_price', '')
        })
    return render_template('create-page.html', frames=frames)


@app.route('/my-builds.html')
def my_builds():
    import json
    builds_file = os.path.join(BASE_DIR, 'saved_builds.json')
    builds = []
    try:
        with open(builds_file, 'r') as f:
            builds = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        builds = []
    
    return render_template('my-builds.html', builds=builds)


@app.route('/loadBuild/<int:build_index>', methods=['GET'])
def loadBuild(build_index):
    import json
    builds_file = os.path.join(BASE_DIR, 'saved_builds.json')
    try:
        with open(builds_file, 'r') as f:
            builds = json.load(f)
        
        if 0 <= build_index < len(builds):
            build = builds[build_index]
            
            # Prepare data for rendering on create-page2.html
            form_data = {
                'image': build['frame'].get('image', ''),
                'product_name': build['frame'].get('name', ''),
                'brand': build['frame'].get('brand', ''),
                'price': build['frame'].get('price', ''),
                'battery_name': build['battery'].get('name', ''),
                'battery_price': build['battery'].get('price', ''),
                'kit_name': build['kit'].get('name', ''),
                'kit_price': build['kit'].get('price', '')
            }
            
            # Add extras
            extras_mapping = [
                ('torque_arms', 'torque_arm_name', 'torque_arm_price'),
                ('brakes', 'brake_name', 'brake_price'),
                ('tires', 'tire_name', 'tire_price'),
                ('throttle', 'surronthrottle_name', 'surronthrottle_price'),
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
            kits = []
            for i in range(len(DF_KITS)):
                kits.append({
                    'kit_name': DF_KITS.loc[i, 'kit_name'],
                    'price': DF_KITS.loc[i, 'price'] if 'price' in DF_KITS.columns else ''
                })
            
            form_data['batteries'] = []
            form_data['kits'] = kits
            form_data['editing_build_index'] = build_index
            form_data['current_build_name'] = build.get('build_name', 'Unnamed Build')
            form_data['success_message'] = f"Loaded build: {build.get('build_name', 'Unnamed Build')}"
            
            # Need to include all dropdown data
            form_data['torque_arms'] = [{'name': DF_TORQUE_ARMS.loc[i, 'torque_arm_name'], 'price': DF_TORQUE_ARMS.loc[i, 'torque_arm_price']} for i in range(len(DF_TORQUE_ARMS))]
            form_data['brakes'] = [{'brake_name': DF_BRAKES.loc[i, 'brake_name'], 'brake_price': DF_BRAKES.loc[i, 'brake_price']} for i in range(len(DF_BRAKES))]
            form_data['tires'] = [{'tire_name': DF_TIRES.loc[i, 'tire_name'], 'tire_price': DF_TIRES.loc[i, 'tire_price']} for i in range(len(DF_TIRES))]
            form_data['surronthrottles'] = [{'throttle_name': DF_SURRONTHROTTLE.loc[i, 'throttle_name'], 'throttle_price': DF_SURRONTHROTTLE.loc[i, 'throttle_price']} for i in range(len(DF_SURRONTHROTTLE))]
            form_data['seats'] = [{'seat_name': DF_SEATS.loc[i, 'seat_name'], 'seat_price': DF_SEATS.loc[i, 'seat_price']} for i in range(len(DF_SEATS))]
            form_data['pegs'] = [{'peg_name': DF_PEGS.loc[i, 'peg_name'], 'peg_price': DF_PEGS.loc[i, 'peg_price']} for i in range(len(DF_PEGS))]
            form_data['lights'] = [{'light_name': DF_LIGHTS.loc[i, 'light_name'], 'light_price': DF_LIGHTS.loc[i, 'light_price']} for i in range(len(DF_LIGHTS))]
            form_data['brakerotors'] = [{'rotor_name': DF_BRAKEROTORS.loc[i, 'rotor_name'], 'rotor_price': DF_BRAKEROTORS.loc[i, 'rotor_price']} for i in range(len(DF_BRAKEROTORS))]
            form_data['forks'] = [{'fork_name': DF_FORKS.loc[i, 'fork_name'], 'fork_price': DF_FORKS.loc[i, 'fork_price']} for i in range(len(DF_FORKS))]
            form_data['grips'] = [{'grip_name': DF_GRIPS.loc[i, 'grip_name'], 'grip_price': DF_GRIPS.loc[i, 'grip_price']} for i in range(len(DF_GRIPS))]
            form_data['batterybags'] = [{'bag_name': DF_BATTERYBAGS.loc[i, 'bag_name'], 'bag_price': DF_BATTERYBAGS.loc[i, 'bag_price']} for i in range(len(DF_BATTERYBAGS))]
            form_data['frontplates'] = [{'plate_name': DF_FRONTPLATE.loc[i, 'plate_name'], 'plate_price': DF_FRONTPLATE.loc[i, 'plate_price']} for i in range(len(DF_FRONTPLATE))]
            
            return render_template('create-page2.html', **form_data)
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    
    return redirect('/my-builds.html')


@app.route('/updateBuild/<int:build_index>', methods=['POST'])
def updateBuild(build_index):
    import json
    import datetime
    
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
    builds_file = os.path.join(BASE_DIR, 'saved_builds.json')
    try:
        with open(builds_file, 'r') as f:
            builds = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        builds = []
    
    # Check for duplicate build name (excluding current build being updated)
    for i, build in enumerate(builds):
        if i != build_index and build.get('build_name', '').lower() == build_name.lower():
            # Return error message
            form_data = request.form.to_dict()
            form_data['error_message'] = f"Error: Build name '{build_name}' is already in use. Please choose a different name."
            form_data['editing_build_index'] = build_index
            return render_template('create-page2.html', **form_data)
    
    # Collect all build data from form
    build_data = {
        'build_name': build_name,
        'timestamp': datetime.datetime.now().isoformat(),
        'frame': {
            'name': request.form.get('product_name', ''),
            'brand': request.form.get('brand', ''),
            'price': request.form.get('price', ''),
            'image': request.form.get('image', '')
        },
        'battery': {
            'name': request.form.get('battery_name', ''),
            'price': request.form.get('battery_price', '')
        },
        'kit': {
            'name': request.form.get('kit_name', ''),
            'price': request.form.get('kit_price', '')
        },
        'extras': {}
    }
    
    # Add all optional extras if they exist
    extras_list = [
        ('torque_arm_name', 'torque_arm_price', 'torque_arms'),
        ('brake_name', 'brake_price', 'brakes'),
        ('tire_name', 'tire_price', 'tires'),
        ('surronthrottle_name', 'surronthrottle_price', 'throttle'),
        ('seat_name', 'seat_price', 'seat'),
        ('peg_name', 'peg_price', 'pegs'),
        ('light_name', 'light_price', 'lights'),
        ('brakerotor_name', 'brakerotor_price', 'brake_rotors'),
        ('fork_name', 'fork_price', 'fork'),
        ('grip_name', 'grip_price', 'grips'),
        ('batterybag_name', 'batterybag_price', 'battery_bag'),
        ('frontplate_name', 'frontplate_price', 'front_plate')
    ]
    
    for name_key, price_key, label in extras_list:
        name_val = request.form.get(name_key, '')
        price_val = request.form.get(price_key, '')
        if name_val:
            build_data['extras'][label] = {'name': name_val, 'price': price_val}
    
    # Update build in JSON file (builds already loaded for duplicate check)
    if 0 <= build_index < len(builds):
        builds[build_index] = build_data
        
        with open(builds_file, 'w') as f:
            json.dump(builds, f, indent=2)
    
    # Return to the same page with success message and preserve build name
    form_data = request.form.to_dict()
    form_data['success_message'] = f"'{build_name}' updated successfully"
    form_data['current_build_name'] = build_name  # Preserve the build name in input
    return render_template('create-page2.html', **form_data)


@app.route('/deleteBuild/<int:build_index>', methods=['POST'])
def deleteBuild(build_index):
    import json
    builds_file = os.path.join(BASE_DIR, 'saved_builds.json')
    try:
        with open(builds_file, 'r') as f:
            builds = json.load(f)
        
        if 0 <= build_index < len(builds):
            builds.pop(build_index)
            
            with open(builds_file, 'w') as f:
                json.dump(builds, f, indent=2)
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    
    return redirect('/my-builds.html')


@app.route('/renameBuild/<int:build_index>', methods=['POST'])
def renameBuild(build_index):
    import json
    new_name = request.form.get('new_name', '').strip()
    
    if not new_name:
        return redirect('/my-builds.html')
    
    builds_file = os.path.join(BASE_DIR, 'saved_builds.json')
    try:
        with open(builds_file, 'r') as f:
            builds = json.load(f)
        
        # Check for duplicate names (excluding current build)
        for i, build in enumerate(builds):
            if i != build_index and build.get('build_name', '').lower() == new_name.lower():
                # Redirect back with error (we could pass a message but for simplicity just redirect)
                return redirect('/my-builds.html')
        
        if 0 <= build_index < len(builds):
            builds[build_index]['build_name'] = new_name
            
            with open(builds_file, 'w') as f:
                json.dump(builds, f, indent=2)
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    
    return redirect('/my-builds.html')


@app.route('/addBuildToCart/<int:build_index>', methods=['POST'])
def addBuildToCart(build_index):
    """Add a saved build to the shopping cart and redirect to cart page."""
    import json
    builds_file = os.path.join(BASE_DIR, 'saved_builds.json')
    
    # Check if this is a forced add (user confirmed duplicate)
    force_add = request.form.get('force_add', 'false') == 'true'
    
    try:
        with open(builds_file, 'r') as f:
            builds = json.load(f)
        
        if 0 <= build_index < len(builds):
            build = builds[build_index]
            build_name = build.get('build_name', 'Unnamed Build')
            
            # Check if build already exists in cart (unless force_add is true)
            if not force_add:
                cart = session.get('cart', [])
                for item in cart:
                    if item.get('build_name', '').lower() == build_name.lower():
                        # Build already in cart - return to my-builds with flag
                        return redirect(f'/my-builds.html?duplicate={build_index}')
            
            # Convert saved build to cart format
            cart_item = {
                'build_name': build_name,
                'frame': {
                    'name': build['frame'].get('name', ''),
                    'brand': build['frame'].get('brand', ''),
                    'price': build['frame'].get('price', ''),
                    'image': build['frame'].get('image', ''),
                    'link': ''  # Could fetch from CSV if needed
                },
                'battery': {
                    'name': build['battery'].get('name', ''),
                    'price': build['battery'].get('price', ''),
                    'link': ''
                },
                'kit': {
                    'name': build['kit'].get('name', ''),
                    'price': build['kit'].get('price', ''),
                    'link': ''
                },
                'extras': {}
            }
            
            # Add extras from saved build
            if 'extras' in build:
                for extra_key, extra_data in build['extras'].items():
                    cart_item['extras'][extra_key] = {
                        'name': extra_data.get('name', ''),
                        'price': extra_data.get('price', ''),
                        'link': ''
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


@app.route('/contact.html')
def contact_page():
    return render_template('contact.html')


@app.route('/checkout.html')
def checkout():
    """Display checkout page with all cart items and purchase links."""
    cart_items = session.get('cart', [])
    
    # Calculate total price
    total_price = 0
    for item in cart_items:
        try:
            # Add frame price
            if item.get('frame', {}).get('price'):
                price_str = item['frame']['price'].replace('£', '').replace(',', '')
                total_price += float(price_str)
            
            # Add battery price
            if item.get('battery', {}).get('price'):
                total_price += float(item['battery']['price'])
            
            # Add kit price
            if item.get('kit', {}).get('price'):
                total_price += float(item['kit']['price'])
            
            # Add extras prices
            for extra_name, extra_data in item.get('extras', {}).items():
                if extra_data.get('price'):
                    total_price += float(extra_data['price'])
        except (ValueError, TypeError):
            pass
    
    return render_template('checkout.html', cart_items=cart_items, total_price=total_price)


@app.route('/completeCheckout', methods=['POST'])
def completeCheckout():
    """Complete the checkout process and clear the cart."""
    session['cart'] = []
    session.modified = True
    return render_template('shopping-cart.html', 
                         cart_items=[], 
                         total_price=0,
                         success_message='Order completed! Your cart has been cleared.')


@app.route('/shopping-cart.html')
def shopping_cart():
    cart_items = session.get('cart', [])
    
    # Calculate total price
    total_price = 0
    for item in cart_items:
        try:
            # Add frame price
            if item.get('frame', {}).get('price'):
                price_str = item['frame']['price'].replace('£', '').replace(',', '')
                total_price += float(price_str)
            
            # Add battery price
            if item.get('battery', {}).get('price'):
                total_price += float(item['battery']['price'])
            
            # Add kit price
            if item.get('kit', {}).get('price'):
                total_price += float(item['kit']['price'])
            
            # Add extras prices
            for extra_name, extra_data in item.get('extras', {}).items():
                if extra_data.get('price'):
                    total_price += float(extra_data['price'])
        except (ValueError, TypeError):
            pass
    
    return render_template('shopping-cart.html', cart_items=cart_items, total_price=total_price)


@app.route('/addToCart', methods=['POST'])
def addToCart():
    """Add current build to shopping cart."""
    # Get build name from form
    build_name = request.form.get('build_name', 'Unnamed Build')
    
    # Get frame data from CSV to include link
    frame_image = request.form.get('image', '')
    frame_name = request.form.get('product_name', '')
    
    # Try to find frame link from CSV
    frame_link = ''
    try:
        frame_match = DF_FRAMES[DF_FRAMES['product_name'] == frame_name]
        if not frame_match.empty and 'product_link' in DF_FRAMES.columns:
            frame_link = frame_match.iloc[0].get('product_link', '')
    except:
        pass
    
    # Get battery link from CSV
    battery_name = request.form.get('battery_name', '')
    battery_link = ''
    try:
        battery_match = DF_BATTERIES[DF_BATTERIES['name'] == battery_name]
        if not battery_match.empty and 'link' in DF_BATTERIES.columns:
            battery_link = battery_match.iloc[0].get('link', '')
    except:
        pass
    
    # Get kit link from CSV
    kit_name = request.form.get('kit_name', '')
    kit_link = ''
    try:
        kit_match = DF_KITS[DF_KITS['kit_name'] == kit_name]
        if not kit_match.empty and 'link' in DF_KITS.columns:
            kit_link = kit_match.iloc[0].get('link', '')
    except:
        pass
    
    # Get all build data from form
    build_data = {
        'build_name': build_name,
        'frame': {
            'name': request.form.get('product_name', ''),
            'brand': request.form.get('brand', ''),
            'colour': request.form.get('colour', ''),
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
    
    # Add all optional extras with their links
    extras_list = [
        ('torque_arm_name', 'torque_arm_price', 'Torque Arms', DF_TORQUE_ARMS, 'torque_arm_name', 'torque_arm_link'),
        ('brake_name', 'brake_price', 'Brakes', DF_BRAKES, 'brake_name', 'brake_link'),
        ('tire_name', 'tire_price', 'Tires', DF_TIRES, 'tire_name', 'tire_link'),
        ('surronthrottle_name', 'surronthrottle_price', 'Throttle', DF_SURRONTHROTTLE, 'throttle_name', 'throttle_link'),
        ('seat_name', 'seat_price', 'Seat', DF_SEATS, 'seat_name', 'seat_link'),
        ('peg_name', 'peg_price', 'Pegs', DF_PEGS, 'peg_name', 'peg_link'),
        ('light_name', 'light_price', 'Lights', DF_LIGHTS, 'light_name', 'light_link'),
        ('brakerotor_name', 'brakerotor_price', 'Brake Rotors', DF_BRAKEROTORS, 'rotor_name', 'rotor_link'),
        ('fork_name', 'fork_price', 'Fork', DF_FORKS, 'fork_name', 'fork_link'),
        ('grip_name', 'grip_price', 'Grips', DF_GRIPS, 'grip_name', 'grip_link'),
        ('batterybag_name', 'batterybag_price', 'Battery Bag', DF_BATTERYBAGS, 'bag_name', 'bag_link'),
        ('frontplate_name', 'frontplate_price', 'Front Plate', DF_FRONTPLATE, 'plate_name', 'plate_link')
    ]
    
    for name_key, price_key, label, df, df_name_col, df_link_col in extras_list:
        name_val = request.form.get(name_key, '')
        price_val = request.form.get(price_key, '')
        if name_val:
            link_val = ''
            try:
                match = df[df[df_name_col] == name_val]
                if not match.empty and df_link_col in df.columns:
                    link_val = match.iloc[0].get(df_link_col, '')
            except:
                pass
            build_data['extras'][label] = {'name': name_val, 'price': price_val, 'link': link_val}
    
    # Add to session cart
    if 'cart' not in session:
        session['cart'] = []
    
    session['cart'].append(build_data)
    session.modified = True
    
    # Return to the same page with success message and preserve build name
    form_data = request.form.to_dict()
    form_data['success_message'] = 'Build added to cart!'
    form_data['current_build_name'] = build_name  # Preserve the build name in input
    return render_template('create-page2.html', **form_data)


@app.route('/removeFromCart/<int:index>', methods=['POST'])
def removeFromCart(index):
    """Remove item from cart by index."""
    cart = session.get('cart', [])
    if 0 <= index < len(cart):
        cart.pop(index)
        session['cart'] = cart
        session.modified = True
    return redirect('/shopping-cart.html')


@app.route('/clearCart', methods=['POST'])
def clearCart():
    """Clear all items from cart."""
    session['cart'] = []
    session.modified = True
    return redirect('/shopping-cart.html')


@app.route('/saveBuild', methods=['POST'])
def saveBuild():
    import json
    import datetime
    
    # Get the build name from the form
    build_name = request.form.get('build_name', 'Unnamed Build')
    
    # Validate build name
    name_validation = validate_build_name(build_name)
    if not name_validation['valid']:
        # Return error to template
        form_data = request.form.to_dict()
        form_data['error_message'] = f"Error: {name_validation['message']}"
        return render_template('create-page2.html', **form_data)
    
    # Sanitize build name
    build_name = sanitize_input(build_name)
    
    # Check for duplicate build name
    builds_file = os.path.join(BASE_DIR, 'saved_builds.json')
    try:
        with open(builds_file, 'r') as f:
            existing_builds = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        existing_builds = []
    
    # Check if build name already exists
    for build in existing_builds:
        if build.get('build_name', '').lower() == build_name.lower():
            # Return error message
            form_data = request.form.to_dict()
            form_data['error_message'] = f"Error: Build name '{build_name}' is already in use. Please choose a different name."
            return render_template('create-page2.html', **form_data)
    
    # Collect all build data from form
    build_data = {
        'build_name': build_name,
        'timestamp': datetime.datetime.now().isoformat(),
        'frame': {
            'name': request.form.get('product_name', ''),
            'brand': request.form.get('brand', ''),
            'price': request.form.get('price', ''),
            'image': request.form.get('image', '')
        },
        'battery': {
            'name': request.form.get('battery_name', ''),
            'price': request.form.get('battery_price', '')
        },
        'kit': {
            'name': request.form.get('kit_name', ''),
            'price': request.form.get('kit_price', '')
        },
        'extras': {}
    }
    
    # Add all optional extras if they exist
    extras_list = [
        ('torque_arm_name', 'torque_arm_price', 'torque_arms'),
        ('brake_name', 'brake_price', 'brakes'),
        ('tire_name', 'tire_price', 'tires'),
        ('surronthrottle_name', 'surronthrottle_price', 'throttle'),
        ('seat_name', 'seat_price', 'seat'),
        ('peg_name', 'peg_price', 'pegs'),
        ('light_name', 'light_price', 'lights'),
        ('brakerotor_name', 'brakerotor_price', 'brake_rotors'),
        ('fork_name', 'fork_price', 'fork'),
        ('grip_name', 'grip_price', 'grips'),
        ('batterybag_name', 'batterybag_price', 'battery_bag'),
        ('frontplate_name', 'frontplate_price', 'front_plate')
    ]
    
    for name_key, price_key, label in extras_list:
        name_val = request.form.get(name_key, '')
        price_val = request.form.get(price_key, '')
        if name_val:
            build_data['extras'][label] = {'name': name_val, 'price': price_val}
    
    # Save to JSON file (builds already loaded for duplicate check)
    existing_builds.append(build_data)
    
    with open(builds_file, 'w') as f:
        json.dump(existing_builds, f, indent=2)
    
    # Return to the same page with success message and preserve build name
    form_data = request.form.to_dict()
    form_data['success_message'] = f"'{build_name}' saved to builds"
    form_data['current_build_name'] = build_name  # Preserve the build name in input
    return render_template('create-page2.html', **form_data)


@app.route('/index.html')
def index_html():
    # Get frame data for showcase (frames 1, 5, 8 = indices 0, 4, 7)
    showcase_frames = [
        {
            'product_name': DF_FRAMES.loc[0, 'product_name'],
            'brand': DF_FRAMES.loc[0, 'brand'],
            'colour': DF_FRAMES.loc[0, 'colour'],
            'price': DF_FRAMES.loc[0, 'product_price'],
            'image': 'ProductImages/Frame1XX.png'
        },
        {
            'product_name': DF_FRAMES.loc[4, 'product_name'],
            'brand': DF_FRAMES.loc[4, 'brand'],
            'colour': DF_FRAMES.loc[4, 'colour'],
            'price': DF_FRAMES.loc[4, 'product_price'],
            'image': 'ProductImages/Frame5XX.png'
        },
        {
            'product_name': DF_FRAMES.loc[7, 'product_name'],
            'brand': DF_FRAMES.loc[7, 'brand'],
            'colour': DF_FRAMES.loc[7, 'colour'],
            'price': DF_FRAMES.loc[7, 'product_price'],
            'image': 'ProductImages/Frame8XX.png'
        }
    ]
    return render_template('index.html', showcase_frames=showcase_frames)


@app.route('/submitFrame', methods=['POST'])
def submitFrame():
    option = request.form.get('option')
    if not option:
        return redirect('/create-page2')

    frame_index = int(option.replace('frame', '')) - 1
    product_name = DF_FRAMES.loc[frame_index, 'product_name']
    brand = DF_FRAMES.loc[frame_index, 'brand']
    colour = DF_FRAMES.loc[frame_index, 'colour'] if 'colour' in DF_FRAMES.columns else ''
    price = DF_FRAMES.loc[frame_index, 'product_price'] if 'product_price' in DF_FRAMES.columns else ''
    # Use the frame-only image by default (FrameN.png) so initial view shows just the frame
    image = DF_FRAMES.loc[frame_index].get('image', f"ProductImages/Frame{frame_index+1}.png")

    # Build batteries list for selection
    batteries = []
    for i in range(len(DF_BATTERIES)):
        batteries.append({
            'ID': i + 1,
            'name': DF_BATTERIES.loc[i, 'name'],
            'price': DF_BATTERIES.loc[i, 'price'] if 'price' in DF_BATTERIES.columns else ''
        })

    return render_template('create-page2.html',
                           image=image,
                           frame_with_battery='',
                           frame_with_battery_kit='',
                           product_name=product_name,
                           brand=brand,
                           colour=colour,
                           price=price,
                           batteries=batteries,
                           kits=[])


@app.route('/submitBattery', methods=['POST'])
def submitBattery():
    option = request.form.get('option')
    if not option:
        return redirect('/create-page2')
    # Accept either numeric option (battery ID) or 'batteryN' labels
    try:
        battery_index = int(option.replace('battery', '')) - 1
    except Exception:
        battery_index = int(option) - 1

    battery_name = DF_BATTERIES.loc[battery_index, 'name']
    battery_price = DF_BATTERIES.loc[battery_index, 'price'] if 'price' in DF_BATTERIES.columns else ''

    # Preserve frame data passed as hidden fields
    image = request.form.get('image') or ''
    frame_with_battery_kit = request.form.get('frame_with_battery_kit') or ''
    product_name = request.form.get('product_name') or ''
    brand = request.form.get('brand') or ''
    colour = request.form.get('colour') or ''
    frame_price = request.form.get('price') or ''


    # Derive a frame-with-battery image name from the base frame image
    frame_with_battery = image
    if image and image.lower().endswith('.png'):
        base, ext = os.path.splitext(image)
        frame_with_battery = f"{base}X{ext}"

    # Also populate frame_with_battery_kit (used by the kit selection form) with the
    # current frame+battery image so the next step can derive the kit overlay.
    frame_with_battery_kit = frame_with_battery

    # Build kits list for next selection
    kits = []
    for i in range(len(DF_KITS)):
        kits.append({
            'id': i + 1,
            'kit_name': DF_KITS.loc[i, 'kit_name'],
            'price': DF_KITS.loc[i, 'price'] if 'price' in DF_KITS.columns else ''
        })

    return render_template('create-page2.html',
                           image=frame_with_battery,
                           frame_with_battery=frame_with_battery,
                           frame_with_battery_kit=frame_with_battery_kit,
                           product_name=product_name,
                           brand=brand,
                           colour=colour,
                           price=frame_price,
                           battery_name=battery_name,
                           battery_price=battery_price,
                           battery_index=battery_index + 1,
                           batteries=[],
                           kits=kits)


@app.route('/submitKit', methods=['POST'])
def submitKit():
    option = request.form.get('option')
    if not option:
        return redirect('/create-page2')

    kit_index = int(option.replace('kit', '')) - 1
    kit_name = DF_KITS.loc[kit_index, 'kit_name']
    kit_price = DF_KITS.loc[kit_index, 'price'] if 'price' in DF_KITS.columns else ''

    # Preserve hidden frame/battery data (this is the frame-with-battery image)
    frame_with_battery = request.form.get('frame_with_battery_kit') or ''
    product_name = request.form.get('product_name') or ''
    brand = request.form.get('brand') or ''
    colour = request.form.get('colour') or ''
    frame_price = request.form.get('price') or ''
    battery_name = request.form.get('battery_name') or ''
    battery_price = request.form.get('battery_price') or ''

    # Derive a frame-with-battery+kit image by appending an extra 'X' before the extension
    frame_with_battery_kit_image = frame_with_battery
    if frame_with_battery and frame_with_battery.lower().endswith('.png'):
        base, ext = os.path.splitext(frame_with_battery)
        frame_with_battery_kit_image = f"{base}X{ext}"

    # Build brakes list to show Optional Extras section
    brakes = []
    for i in range(len(DF_BRAKES)):
        brakes.append({
            'brake_name': DF_BRAKES.loc[i, 'brake_name'],
            'brake_price': DF_BRAKES.loc[i, 'brake_price'],
        })

    # Build torque arms list as well so the Optional Extras can render them like brakes
    torque_arms = []
    for i in range(len(DF_TORQUE_ARMS)):
        torque_arms.append({
            'name': DF_TORQUE_ARMS.loc[i, 'torque_arm_name'],
            'price': DF_TORQUE_ARMS.loc[i, 'torque_arm_price'],
            'link': DF_TORQUE_ARMS.loc[i].get('torque_arm_link', '') if 'torque_arm_link' in DF_TORQUE_ARMS.columns else ''
        })

    # Build tires list for Optional Extras
    tires = []
    for i in range(len(DF_TIRES)):
        tires.append({
            'tire_name': DF_TIRES.loc[i, 'tire_name'],
            'tire_price': DF_TIRES.loc[i, 'tire_price'],
            'tire_link': DF_TIRES.loc[i].get('tire_link', '') if 'tire_link' in DF_TIRES.columns else ''
        })

    # Build surronthrottle list for Optional Extras
    surronthrottles = []
    for i in range(len(DF_SURRONTHROTTLE)):
        surronthrottles.append({
            'throttle_name': DF_SURRONTHROTTLE.loc[i, 'throttle_name'],
            'throttle_price': DF_SURRONTHROTTLE.loc[i, 'throttle_price'],
            'throttle_link': DF_SURRONTHROTTLE.loc[i].get('throttle_link', '') if 'throttle_link' in DF_SURRONTHROTTLE.columns else ''
        })

    # Build seats list for Optional Extras
    seats = []
    for i in range(len(DF_SEATS)):
        seats.append({
            'seat_name': DF_SEATS.loc[i, 'seat_name'],
            'seat_price': DF_SEATS.loc[i, 'seat_price'],
            'seat_link': DF_SEATS.loc[i].get('seat_link', '') if 'seat_link' in DF_SEATS.columns else ''
        })

    # Build pegs list for Optional Extras
    pegs = []
    for i in range(len(DF_PEGS)):
        pegs.append({
            'peg_name': DF_PEGS.loc[i, 'peg_name'],
            'peg_price': DF_PEGS.loc[i, 'peg_price'],
            'peg_link': DF_PEGS.loc[i].get('peg_link', '') if 'peg_link' in DF_PEGS.columns else ''
        })

    # Build lights list for Optional Extras
    lights = []
    for i in range(len(DF_LIGHTS)):
        lights.append({
            'light_name': DF_LIGHTS.loc[i, 'light_name'],
            'light_price': DF_LIGHTS.loc[i, 'light_price'],
            'light_link': DF_LIGHTS.loc[i].get('light_link', '') if 'light_link' in DF_LIGHTS.columns else ''
        })

    # Build brakerotors list for Optional Extras
    brakerotors = []
    for i in range(len(DF_BRAKEROTORS)):
        brakerotors.append({
            'rotor_name': DF_BRAKEROTORS.loc[i, 'rotor_name'],
            'rotor_price': DF_BRAKEROTORS.loc[i, 'rotor_price'],
            'rotor_link': DF_BRAKEROTORS.loc[i].get('rotor_link', '') if 'rotor_link' in DF_BRAKEROTORS.columns else ''
        })

    # Build forks list for Optional Extras
    forks = []
    for i in range(len(DF_FORKS)):
        forks.append({
            'fork_name': DF_FORKS.loc[i, 'fork_name'],
            'fork_price': DF_FORKS.loc[i, 'fork_price'],
            'fork_link': DF_FORKS.loc[i].get('fork_link', '') if 'fork_link' in DF_FORKS.columns else ''
        })

    # Build grips list for Optional Extras
    grips = []
    for i in range(len(DF_GRIPS)):
        grips.append({
            'grip_name': DF_GRIPS.loc[i, 'grip_name'],
            'grip_price': DF_GRIPS.loc[i, 'grip_price'],
            'grip_link': DF_GRIPS.loc[i].get('grip_link', '') if 'grip_link' in DF_GRIPS.columns else ''
        })

    # Build batterybags list for Optional Extras
    batterybags = []
    for i in range(len(DF_BATTERYBAGS)):
        batterybags.append({
            'bag_name': DF_BATTERYBAGS.loc[i, 'bag_name'],
            'bag_price': DF_BATTERYBAGS.loc[i, 'bag_price'],
            'bag_link': DF_BATTERYBAGS.loc[i].get('bag_link', '') if 'bag_link' in DF_BATTERYBAGS.columns else ''
        })

    # Build frontplate list for Optional Extras
    frontplates = []
    for i in range(len(DF_FRONTPLATE)):
        frontplates.append({
            'plate_name': DF_FRONTPLATE.loc[i, 'plate_name'],
            'plate_price': DF_FRONTPLATE.loc[i, 'plate_price'],
            'plate_link': DF_FRONTPLATE.loc[i].get('plate_link', '') if 'plate_link' in DF_FRONTPLATE.columns else ''
        })

    return render_template('create-page2.html',
                           image=frame_with_battery_kit_image,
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
                           kits=[],
                           batteries=[],
                           brakes=brakes,
                           torque_arms=torque_arms,
                           tires=tires,
                           surronthrottles=surronthrottles,
                           seats=seats,
                           pegs=pegs,
                           lights=lights,
                           brakerotors=brakerotors,
                           forks=forks,
                           grips=grips,
                           batterybags=batterybags,
                           frontplates=frontplates)


@app.route('/submitTorqueArms', methods=['POST'])
def submitTorqueArms():
    return handle_product_selection('torque_arms')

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

@app.route('/submitSurronThrottle', methods=['POST'])
def submitSurronThrottle():
    return handle_product_selection('surronthrottles')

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


# New algorithm-based routes for enhanced functionality

@app.route('/api/search', methods=['GET'])
def search_api():
    """
    Search endpoint using search algorithm
    Query params: q (search term), category (frames/batteries/kits)
    """
    query = request.args.get('q', '')
    category = request.args.get('category', 'frames')
    
    # Validate search query
    validation = validate_search_query(query)
    if not validation['valid']:
        return jsonify({'error': validation['message']}), 400
    
    sanitized_query = validation['sanitized']
    
    # Get products based on category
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
    """
    Filter endpoint using price range algorithm
    Query params: category, min_price, max_price, sort_by, order
    """
    category = request.args.get('category', 'frames')
    min_price = request.args.get('min_price', type=float)
    max_price = request.args.get('max_price', type=float)
    sort_by = request.args.get('sort_by', 'price')
    order = request.args.get('order', 'asc')
    
    # Get products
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
    """
    Compatibility checking endpoint
    Uses voltage matching algorithm to validate battery-kit compatibility
    """
    data = request.json
    battery_id = data.get('battery_id')
    kit_id = data.get('kit_id')
    
    if not battery_id or not kit_id:
        return jsonify({'error': 'Battery and kit IDs required'}), 400
    
    # Get battery and kit data
    batteries = get_all_batteries()
    kits = get_all_kits()
    
    battery = next((b for b in batteries if str(b.get('product_id')) == str(battery_id)), None)
    kit = next((k for k in kits if str(k.get('product_id')) == str(kit_id)), None)
    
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
    """
    Recommendation endpoint
    Uses voltage matching to suggest compatible kits for selected battery
    """
    data = request.json
    battery_id = data.get('battery_id')
    
    if not battery_id:
        return jsonify({'error': 'Battery ID required'}), 400
    
    batteries = get_all_batteries()
    kits = get_all_kits()
    
    battery = next((b for b in batteries if str(b.get('product_id')) == str(battery_id)), None)
    
    if not battery:
        return jsonify({'error': 'Battery not found'}), 404
    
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
    """
    Price calculation endpoint with validation
    """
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
