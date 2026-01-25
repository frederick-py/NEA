import pandas as pd
import sqlite3
import os
from database import get_db_connection, init_db

def migrate_csv_to_db():
    """Migrate all CSV data to SQLite database"""
    
    # Initialize database
    init_db()
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    
    # Migrate Frames
    print("Migrating frames...")
    df_frames = pd.read_csv(os.path.join(BASE_DIR, 'frames.csv'))
    for _, row in df_frames.iterrows():
        cursor.execute('''
            INSERT INTO frames (product_name, brand, colour, image_url, product_price, product_link)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (row['product_name'], row['brand'], row['colour'], row['image_url'], 
              row['product_price'], row['product_link']))
    
    # Migrate Batteries
    print("Migrating batteries...")
    df_batteries = pd.read_csv(os.path.join(BASE_DIR, 'batteries.csv'))
    for _, row in df_batteries.iterrows():
        cursor.execute('''
            INSERT INTO batteries (name, voltage, bms_rating, product_id, price)
            VALUES (?, ?, ?, ?, ?)
        ''', (row['name'], row['voltage'], row['bms_rating'], row['ID'], row['price']))
    
    # Migrate Kits
    print("Migrating kits...")
    df_kits = pd.read_csv(os.path.join(BASE_DIR, 'kits.csv'))
    for _, row in df_kits.iterrows():
        cursor.execute('''
            INSERT INTO kits (kit_name, voltage, product_id, price, motor_power, controller_amp, 
                            controller_type, display_type, wheel_size, features)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (row['kit_name'], row['voltage'], row['ID'], row['price'], row['motor_power'],
              row['controller_amp'], row['controller_type'], row['display_type'], 
              row['wheel_size'], row['features']))
    
    # Migrate Brakes
    print("Migrating brakes...")
    df_brakes = pd.read_csv(os.path.join(BASE_DIR, 'brakes.csv'))
    for _, row in df_brakes.iterrows():
        cursor.execute('''
            INSERT INTO brakes (brake_name, brake_price)
            VALUES (?, ?)
        ''', (row['brake_name'], row['brake_price']))
    
    # Migrate Torque Arms
    print("Migrating torque arms...")
    df_torque = pd.read_csv(os.path.join(BASE_DIR, '..', 'torquearms.csv'))
    for _, row in df_torque.iterrows():
        cursor.execute('''
            INSERT INTO torque_arms (torque_arm_name, torque_arm_price, torque_arm_link)
            VALUES (?, ?, ?)
        ''', (row['torque_arm_name'], row['torque_arm_price'], row['torque_arm_link']))
    
    # Migrate Tires
    print("Migrating tires...")
    df_tires = pd.read_csv(os.path.join(BASE_DIR, 'tires.csv'))
    for _, row in df_tires.iterrows():
        cursor.execute('''
            INSERT INTO tires (tire_name, tire_price)
            VALUES (?, ?)
        ''', (row['tire_name'], row['tire_price']))
    
    # Migrate Surron Throttle
    print("Migrating surron throttle...")
    df_throttle = pd.read_csv(os.path.join(BASE_DIR, 'surronthrottle.csv'))
    for _, row in df_throttle.iterrows():
        cursor.execute('''
            INSERT INTO surronthrottle (surronthrottle_name, surronthrottle_price)
            VALUES (?, ?)
        ''', (row['throttle_name'], row['throttle_price']))
    
    # Migrate Seats
    print("Migrating seats...")
    df_seats = pd.read_csv(os.path.join(BASE_DIR, 'seats.csv'))
    for _, row in df_seats.iterrows():
        cursor.execute('''
            INSERT INTO seats (seat_name, seat_price)
            VALUES (?, ?)
        ''', (row['seat_name'], row['seat_price']))
    
    # Migrate Pegs
    print("Migrating pegs...")
    df_pegs = pd.read_csv(os.path.join(BASE_DIR, 'pegs.csv'))
    for _, row in df_pegs.iterrows():
        cursor.execute('''
            INSERT INTO pegs (peg_name, peg_price)
            VALUES (?, ?)
        ''', (row['peg_name'], row['peg_price']))
    
    # Migrate Lights
    print("Migrating lights...")
    df_lights = pd.read_csv(os.path.join(BASE_DIR, 'lights.csv'))
    for _, row in df_lights.iterrows():
        cursor.execute('''
            INSERT INTO lights (light_name, light_price)
            VALUES (?, ?)
        ''', (row['light_name'], row['light_price']))
    
    # Migrate Brake Rotors
    print("Migrating brake rotors...")
    df_rotors = pd.read_csv(os.path.join(BASE_DIR, 'brakerotors.csv'))
    for _, row in df_rotors.iterrows():
        cursor.execute('''
            INSERT INTO brakerotors (brakerotor_name, brakerotor_price)
            VALUES (?, ?)
        ''', (row['rotor_name'], row['rotor_price']))
    
    # Migrate Forks
    print("Migrating forks...")
    df_forks = pd.read_csv(os.path.join(BASE_DIR, 'forks.csv'))
    for _, row in df_forks.iterrows():
        cursor.execute('''
            INSERT INTO forks (fork_name, fork_price)
            VALUES (?, ?)
        ''', (row['fork_name'], row['fork_price']))
    
    # Migrate Grips
    print("Migrating grips...")
    df_grips = pd.read_csv(os.path.join(BASE_DIR, 'grips.csv'))
    for _, row in df_grips.iterrows():
        cursor.execute('''
            INSERT INTO grips (grip_name, grip_price)
            VALUES (?, ?)
        ''', (row['grip_name'], row['grip_price']))
    
    # Migrate Battery Bags
    print("Migrating battery bags...")
    df_bags = pd.read_csv(os.path.join(BASE_DIR, 'batterybags.csv'))
    for _, row in df_bags.iterrows():
        cursor.execute('''
            INSERT INTO batterybags (batterybag_name, batterybag_price)
            VALUES (?, ?)
        ''', (row['bag_name'], row['bag_price']))
    
    # Migrate Front Plate
    print("Migrating front plates...")
    df_plate = pd.read_csv(os.path.join(BASE_DIR, 'frontplate.csv'))
    for _, row in df_plate.iterrows():
        cursor.execute('''
            INSERT INTO frontplate (frontplate_name, frontplate_price)
            VALUES (?, ?)
        ''', (row['plate_name'], row['plate_price']))
    
    conn.commit()
    conn.close()
    
    print("\n✅ All data migrated successfully!")
    print(f"Database created at: {os.path.join(BASE_DIR, 'ebike.db')}")

if __name__ == '__main__':
    migrate_csv_to_db()
