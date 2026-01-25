import sqlite3
import os

DATABASE_PATH = os.path.join(os.path.dirname(__file__), 'ebike.db')

def get_db_connection():
    """Create and return a database connection"""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row  # This allows accessing columns by name
    return conn

def init_db():
    """Initialize the database with all required tables"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Frames table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS frames (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT NOT NULL,
            brand TEXT NOT NULL,
            colour TEXT NOT NULL,
            image_url TEXT,
            product_price TEXT NOT NULL,
            product_link TEXT
        )
    ''')
    
    # Batteries table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS batteries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            voltage TEXT NOT NULL,
            bms_rating TEXT NOT NULL,
            product_id TEXT,
            price TEXT NOT NULL
        )
    ''')
    
    # Kits table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS kits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kit_name TEXT NOT NULL,
            voltage TEXT NOT NULL,
            product_id TEXT,
            price TEXT NOT NULL,
            motor_power TEXT,
            controller_amp TEXT,
            controller_type TEXT,
            display_type TEXT,
            wheel_size TEXT,
            features TEXT
        )
    ''')
    
    # Brakes table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS brakes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            brake_name TEXT NOT NULL,
            brake_price TEXT NOT NULL
        )
    ''')
    
    # Torque Arms table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS torque_arms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            torque_arm_name TEXT NOT NULL,
            torque_arm_price TEXT NOT NULL,
            torque_arm_link TEXT
        )
    ''')
    
    # Tires table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tires (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tire_name TEXT NOT NULL,
            tire_price TEXT NOT NULL
        )
    ''')
    
    # Surron Throttle table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS surronthrottle (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            surronthrottle_name TEXT NOT NULL,
            surronthrottle_price TEXT NOT NULL
        )
    ''')
    
    # Seats table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS seats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            seat_name TEXT NOT NULL,
            seat_price TEXT NOT NULL
        )
    ''')
    
    # Pegs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS pegs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            peg_name TEXT NOT NULL,
            peg_price TEXT NOT NULL
        )
    ''')
    
    # Lights table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS lights (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            light_name TEXT NOT NULL,
            light_price TEXT NOT NULL
        )
    ''')
    
    # Brake Rotors table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS brakerotors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            brakerotor_name TEXT NOT NULL,
            brakerotor_price TEXT NOT NULL
        )
    ''')
    
    # Forks table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS forks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fork_name TEXT NOT NULL,
            fork_price TEXT NOT NULL
        )
    ''')
    
    # Grips table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS grips (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            grip_name TEXT NOT NULL,
            grip_price TEXT NOT NULL
        )
    ''')
    
    # Battery Bags table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS batterybags (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            batterybag_name TEXT NOT NULL,
            batterybag_price TEXT NOT NULL
        )
    ''')
    
    # Front Plate table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS frontplate (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            frontplate_name TEXT NOT NULL,
            frontplate_price TEXT NOT NULL
        )
    ''')
    
    # Saved Builds table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS saved_builds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT,
            build_name TEXT NOT NULL,
            frame_name TEXT,
            frame_brand TEXT,
            frame_colour TEXT,
            frame_price TEXT,
            frame_image TEXT,
            battery_name TEXT,
            battery_price TEXT,
            kit_name TEXT,
            kit_price TEXT,
            torque_arm_name TEXT,
            torque_arm_price TEXT,
            brake_name TEXT,
            brake_price TEXT,
            tire_name TEXT,
            tire_price TEXT,
            surronthrottle_name TEXT,
            surronthrottle_price TEXT,
            seat_name TEXT,
            seat_price TEXT,
            peg_name TEXT,
            peg_price TEXT,
            light_name TEXT,
            light_price TEXT,
            brakerotor_name TEXT,
            brakerotor_price TEXT,
            fork_name TEXT,
            fork_price TEXT,
            grip_name TEXT,
            grip_price TEXT,
            batterybag_name TEXT,
            batterybag_price TEXT,
            frontplate_name TEXT,
            frontplate_price TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()
    print("✅ Database initialized successfully!")

if __name__ == '__main__':
    init_db()
