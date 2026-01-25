from bs4 import BeautifulSoup
import json
import html
import csv
import re

# Your HTML content
html_content = '''
<input type="hidden" id="ext_attr" value="{&quot;819_Ov:7&quot;:[&quot;310.00&quot;,&quot;99&quot;,&quot;8&quot;,&quot;48V 24AH BMS40A LG4800&quot;,&quot;0&quot;],&quot;1099_Ov:7&quot;:[&quot;310.00&quot;,&quot;25&quot;,&quot;8&quot;,&quot;48V 24AH BMS40A LG4800 (Bluetooth function)&quot;,&quot;0&quot;],&quot;1037_Ov:7&quot;:[&quot;300.00&quot;,&quot;20&quot;,&quot;8&quot;,&quot;48V 25AH BMS40A&quot;,&quot;0&quot;],&quot;1159_Ov:7&quot;:[&quot;402.00&quot;,&quot;0&quot;,&quot;8&quot;,&quot;48V 25AH Samsung5000 BMS40A&quot;,&quot;0&quot;],&quot;1055_Ov:7&quot;:[&quot;300.00&quot;,&quot;20&quot;,&quot;8&quot;,&quot;48V 25AH BMS40A (Saibaike LOGO)&quot;,&quot;0&quot;],&quot;820_Ov:7&quot;:[&quot;321.00&quot;,&quot;18&quot;,&quot;8&quot;,&quot;52V 24AH BMS40A LG4800&quot;,&quot;0&quot;],&quot;1100_Ov:7&quot;:[&quot;321.00&quot;,&quot;27&quot;,&quot;8&quot;,&quot;52V 24AH BMS40A LG4800 (Bluetooth function)&quot;,&quot;0&quot;],&quot;1054_Ov:7&quot;:[&quot;416.00&quot;,&quot;20&quot;,&quot;8&quot;,&quot;52V 25AH BMS40A Samsung5000&quot;,&quot;0&quot;],&quot;1038_Ov:7&quot;:[&quot;315.00&quot;,&quot;50&quot;,&quot;8&quot;,&quot;52V 25AH BMS40A&quot;,&quot;0&quot;],&quot;1056_Ov:7&quot;:[&quot;315.00&quot;,&quot;14&quot;,&quot;8&quot;,&quot;52V 25AH BMS40A (Saibaike LOGO)&quot;,&quot;0&quot;],&quot;822_Ov:7&quot;:[&quot;321.00&quot;,&quot;0&quot;,&quot;8&quot;,&quot;60V 19.2AH BMS50A LG4800&quot;,&quot;0&quot;],&quot;1238_Ov:7&quot;:[&quot;312.00&quot;,&quot;30&quot;,&quot;8&quot;,&quot;60V 19.2AH BMS50A LG4800&quot;,&quot;0&quot;],&quot;1296_Ov:7&quot;:[&quot;314.00&quot;,&quot;0&quot;,&quot;8&quot;,&quot;52V 20.8AH BMS50A LG5200&quot;,&quot;0&quot;],&quot;1303_Ov:7&quot;:[&quot;319.00&quot;,&quot;30&quot;,&quot;8&quot;,&quot;52V 20.8AH BMS50A LG5200&quot;,&quot;0&quot;]}">
'''

def get_usd_to_gbp_rate():
    """
    Get current USD to GBP exchange rate.
    You can use a fixed rate or fetch from an API.
    """
    # Option 1: Use a fixed exchange rate (update this as needed)
    return 0.79  # 1 USD = 0.79 GBP (example rate)
    
    # Option 2: Uncomment below to fetch live rate from an API (requires requests)
    """
    try:
        import requests
        response = requests.get('https://api.exchangerate-api.com/v4/latest/USD')
        data = response.json()
        return data['rates']['GBP']
    except:
        print("Failed to fetch live exchange rate, using default rate")
        return 0.79
    """

def convert_usd_to_gbp(usd_price, exchange_rate):
    """Convert USD price to GBP"""
    try:
        gbp_price = float(usd_price) * exchange_rate
        return round(gbp_price, 2)
    except ValueError:
        return "N/A"

# Parse the HTML
soup = BeautifulSoup(html_content, 'html.parser')

# Find the input element with id="ext_attr"
ext_attr_input = soup.find('input', {'id': 'ext_attr'})

def extract_voltage_and_bms(name):
    """Extract voltage and BMS rating from battery name"""
    voltage_match = re.search(r'(\d+V)', name)
    voltage = voltage_match.group(1) if voltage_match else "N/A"
    
    bms_match = re.search(r'(BMS\d+A)', name)
    bms_rating = bms_match.group(1) if bms_match else "N/A"
    
    return voltage, bms_rating

if ext_attr_input:
    # Get the value attribute and unescape HTML entities
    value_content = html.unescape(ext_attr_input['value'])
    
    # Parse the JSON content
    try:
        battery_data = json.loads(value_content)
        
        # Get exchange rate
        exchange_rate = get_usd_to_gbp_rate()
        print(f"Using exchange rate: 1 USD = {exchange_rate} GBP")
        
        # Prepare data for CSV
        csv_data = []
        
        for battery_info in battery_data.values():
            # Based on the structure, index 0 appears to be price and index 3 appears to be name
            if len(battery_info) >= 4:
                usd_price = battery_info[0]
                name = battery_info[3]
                voltage, bms_rating = extract_voltage_and_bms(name)
                gbp_price = convert_usd_to_gbp(usd_price, exchange_rate)
                
                csv_data.append({
                    'name': name,
                    'price_usd': usd_price,
                    'price_gbp': gbp_price,
                    'voltage': voltage,
                    'bms_rating': bms_rating
                })
        
        # Write to CSV file
        with open('batteries.csv', 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['name', 'price_usd', 'price_gbp', 'voltage', 'bms_rating']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            # Write header
            writer.writeheader()
            
            # Write data rows
            for battery in csv_data:
                writer.writerow(battery)
        
        print(f"Data successfully exported to batteries.csv")
        print(f"Exchange rate used: 1 USD = {exchange_rate} GBP")
        
        # Also print the data for verification
        print("\nExtracted Battery Data:")
        print("-" * 90)
        for battery in csv_data:
            print(f"Name: {battery['name']}")
            print(f"Price (USD): ${battery['price_usd']}")
            print(f"Price (GBP): £{battery['price_gbp']}")
            print(f"Voltage: {battery['voltage']}")
            print(f"BMS Rating: {battery['bms_rating']}")
            print("-" * 50)
            
    except json.JSONDecodeError as e:
        print(f"Error parsing JSON: {e}")
else:
    print("Input element with id='ext_attr' not found")