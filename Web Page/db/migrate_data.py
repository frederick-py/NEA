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
    
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))  # Web Page/db/
    DATA_DIR = os.path.join(BASE_DIR, '..', 'data')  # Web Page/data/
    
    # Migrate Frames
    print("Migrating frames...")
    df_frames = pd.read_csv(os.path.join(DATA_DIR, 'frames.csv'))
    print("Frames columns:", df_frames.columns.tolist())
    for _, row in df_frames.iterrows():
        cursor.execute('''
            INSERT INTO frames (product_name, brand, colour, image_url, product_price, product_link)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (row['product_name'], row['brand'], row['colour'], row['image_url'], 
              row['product_price'], row['product_link']))
    
    # Migrate Batteries
    print("Migrating batteries...")
    df_batteries = pd.read_csv(os.path.join(DATA_DIR, 'batteries.csv'))
    print("Batteries columns:", df_batteries.columns.tolist())
    for _, row in df_batteries.iterrows():
        cursor.execute('''
            INSERT INTO batteries (name,price,voltage,bms_rating,ID,battery_link)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (row['name'], row['price'], row['voltage'], row['bms_rating'], row['ID'], row['battery_link']))
    
    # Migrate Kits
    print("Migrating kits...")
    df_kits = pd.read_csv(os.path.join(DATA_DIR, 'kits.csv'))
    print("Kits columns:", df_kits.columns.tolist())
    for _, row in df_kits.iterrows():
        cursor.execute('''
            INSERT INTO kits (ID,kit_name,motor_power,controller_amp,controller_type,display_type,wheel_size,price,kit_link)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (row['ID'], row['kit_name'], row['motor_power'], row['controller_amp'], row['controller_type'], 
              row['display_type'], row['wheel_size'], row['price'], row['kit_link']))
    
    # Migrate Brakes
    print("Migrating brakes...")
    df_brakes = pd.read_csv(os.path.join(DATA_DIR, 'brakes.csv'))
    print("Brakes columns:", df_brakes.columns.tolist())
    for _, row in df_brakes.iterrows():
        cursor.execute('''
            INSERT INTO brakes (brake_name, brake_price, brake_link)
            VALUES (?, ?, ?)
        ''', (row['brake_name'], row['brake_price'], row['brake_link']))
    
    
    # Migrate Tires
    print("Migrating tires...")
    df_tires = pd.read_csv(os.path.join(DATA_DIR, 'tires.csv'))
    print("Tires columns:", df_tires.columns.tolist())
    for _, row in df_tires.iterrows():
        cursor.execute('''
            INSERT INTO tires (tire_name, tire_price, tire_link)
            VALUES (?, ?, ?)
        ''', (row['tire_name'], row['tire_price'], row['tire_link']))
    
    # Migrate Seats
    print("Migrating seats...")
    df_seats = pd.read_csv(os.path.join(DATA_DIR, 'seats.csv'))
    print("Seats columns:", df_seats.columns.tolist())
    for _, row in df_seats.iterrows():
        cursor.execute('''
            INSERT INTO seats (seat_name, seat_price, seat_link)
            VALUES (?, ?, ?)
        ''', (row['seat_name'], row['seat_price'], row['seat_link']))
    
    # Migrate Pegs
    print("Migrating pegs...")
    df_pegs = pd.read_csv(os.path.join(DATA_DIR, 'pegs.csv'))
    print("Pegs columns:", df_pegs.columns.tolist())
    for _, row in df_pegs.iterrows():
        cursor.execute('''
            INSERT INTO pegs (peg_name, peg_price, peg_link)
            VALUES (?, ?, ?)
        ''', (row['peg_name'], row['peg_price'], row['peg_link']))
    
    # Migrate Lights
    print("Migrating lights...")
    df_lights = pd.read_csv(os.path.join(DATA_DIR, 'lights.csv'))
    print("Lights columns:", df_lights.columns.tolist())
    for _, row in df_lights.iterrows():
        cursor.execute('''
            INSERT INTO lights (light_name, light_price, light_link)
            VALUES (?, ?, ?)
        ''', (row['light_name'], row['light_price'], row['light_link']))
    
    # Migrate Brake Rotors
    print("Migrating brake rotors...")
    df_rotors = pd.read_csv(os.path.join(DATA_DIR, 'brakerotors.csv'))
    print("Brake rotors columns:", df_rotors.columns.tolist())
    for _, row in df_rotors.iterrows():
        cursor.execute('''
            INSERT INTO brakerotors (rotor_name, rotor_price, rotor_link)
            VALUES (?, ?, ?)
        ''', (row['rotor_name'], row['rotor_price'], row['rotor_link']))
    
    # Migrate Forks
    print("Migrating forks...")
    df_forks = pd.read_csv(os.path.join(DATA_DIR, 'forks.csv'))
    print("Forks columns:", df_forks.columns.tolist())
    for _, row in df_forks.iterrows():
        cursor.execute('''
            INSERT INTO forks (fork_name, fork_price, fork_link)
            VALUES (?, ?, ?)
        ''', (row['fork_name'], row['fork_price'], row['fork_link']))
    
    # Migrate Grips
    print("Migrating grips...")
    df_grips = pd.read_csv(os.path.join(DATA_DIR, 'grips.csv'))
    print("Grips columns:", df_grips.columns.tolist())
    for _, row in df_grips.iterrows():
        cursor.execute('''
            INSERT INTO grips (grip_name, grip_price, grip_link)
            VALUES (?, ?, ?)
        ''', (row['grip_name'], row['grip_price'], row['grip_link']))
    
    # Migrate Battery Bags
    print("Migrating battery bags...")
    df_bags = pd.read_csv(os.path.join(DATA_DIR, 'batterybags.csv'))
    print("Battery bags columns:", df_bags.columns.tolist())
    for _, row in df_bags.iterrows():
        cursor.execute('''
            INSERT INTO batterybags (bag_name, bag_price, bag_link)
            VALUES (?, ?, ?)
        ''', (row['bag_name'], row['bag_price'], row['bag_link']))
    
    # Migrate Front Plate
    print("Migrating front plates...")
    df_plate = pd.read_csv(os.path.join(DATA_DIR, 'frontplate.csv'))
    print("Front plate columns:", df_plate.columns.tolist())
    for _, row in df_plate.iterrows():
        cursor.execute('''
            INSERT INTO frontplate (frontplate_name, frontplate_price, frontplate_link)
            VALUES (?, ?, ?)
        ''', (row['plate_name'], row['plate_price'], row['plate_link']))
    
    conn.commit()
    conn.close()
    
    print("\n All data migrated successfully!")
    print(f"Database created at: {os.path.join(BASE_DIR, '..', 'ebike.db')}")

if __name__ == '__main__':
    migrate_csv_to_db()