import sqlite3
import os

def get_db_connection():
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(BASE_DIR, '..', 'ebike.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Create tables only if they dont exist"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS frames (
            row_id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT,
            brand TEXT,
            colour TEXT,
            image_url TEXT,
            product_price TEXT,
            product_link TEXT
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS batteries (
            row_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            price TEXT,
            voltage TEXT,
            bms_rating TEXT,
            ID TEXT,
            battery_link TEXT
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS kits (
            row_id INTEGER PRIMARY KEY AUTOINCREMENT,
            ID TEXT,
            kit_name TEXT,
            motor_power TEXT,
            controller_amp TEXT,
            controller_type TEXT,
            display_type TEXT,
            wheel_size TEXT,
            price TEXT,
            kit_link TEXT
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS brakes (
            row_id INTEGER PRIMARY KEY AUTOINCREMENT,
            brake_name TEXT,
            brake_price TEXT,
            brake_link TEXT
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tires (
            row_id INTEGER PRIMARY KEY AUTOINCREMENT,
            tire_name TEXT,
            tire_price TEXT,
            tire_link TEXT
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS seats (
            row_id INTEGER PRIMARY KEY AUTOINCREMENT,
            seat_name TEXT,
            seat_price TEXT,
            seat_link TEXT
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS pegs (
            row_id INTEGER PRIMARY KEY AUTOINCREMENT,
            peg_name TEXT,
            peg_price TEXT,
            peg_link TEXT
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS lights (
            row_id INTEGER PRIMARY KEY AUTOINCREMENT,
            light_name TEXT,
            light_price TEXT,
            light_link TEXT
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS brakerotors (
            row_id INTEGER PRIMARY KEY AUTOINCREMENT,
            rotor_name TEXT,
            rotor_price TEXT,
            rotor_link TEXT
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS forks (
            row_id INTEGER PRIMARY KEY AUTOINCREMENT,
            fork_name TEXT,
            fork_price TEXT,
            fork_link TEXT
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS grips (
            row_id INTEGER PRIMARY KEY AUTOINCREMENT,
            grip_name TEXT,
            grip_price TEXT,
            grip_link TEXT
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS batterybags (
            row_id INTEGER PRIMARY KEY AUTOINCREMENT,
            bag_name TEXT,
            bag_price TEXT,
            bag_link TEXT
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS frontplate (
            row_id INTEGER PRIMARY KEY AUTOINCREMENT,
            plate_name TEXT,
            plate_price TEXT,
            plate_link TEXT
        )
    ''')



    conn.commit()
    conn.close()

# Helper functions for database queries to retrieve data for different product categories
def get_all_frames():
    conn = get_db_connection()
    frames = conn.execute('SELECT * FROM frames').fetchall()
    conn.close()
    return frames

def get_frame_by_id(frame_id):
    conn = get_db_connection()
    frame = conn.execute('SELECT * FROM frames WHERE row_id = ?', (frame_id,)).fetchone()
    conn.close()
    return frame

def get_all_batteries():
    conn = get_db_connection()
    batteries = conn.execute('SELECT * FROM batteries').fetchall()
    conn.close()
    return batteries

def get_all_kits():
    conn = get_db_connection()
    kits = conn.execute('SELECT * FROM kits').fetchall()
    conn.close()
    return kits

def get_products_by_table(table_name):
    conn = get_db_connection()
    query = f'SELECT * FROM {table_name}'
    products = conn.execute(query).fetchall()
    conn.close()
    return products