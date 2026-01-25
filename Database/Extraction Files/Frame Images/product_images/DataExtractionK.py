from bs4 import BeautifulSoup
import json
import csv
import re
import requests

class EBikeKitExtractor:
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        })
    
    def fetch_page(self, url):
        """Fetch the HTML content from the provided URL"""
        try:
            print(f"Fetching data from: {url}")
            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            print("Page fetched successfully!")
            return response.text
        except requests.exceptions.RequestException as e:
            print(f"Error fetching the page: {e}")
            return None

    def extract_variations_from_script(self, html_content):
        """Extract variation data from script tags"""
        soup = BeautifulSoup(html_content, 'html.parser')
        variations = []
        
        # Look for script tags that might contain variation data
        scripts = soup.find_all('script')
        
        for script in scripts:
            script_content = script.string
            if not script_content:
                continue
                
            # Look for window.runParams or similar data structures
            patterns = [
                r'window\.runParams\s*=\s*({.*?});',
                r'data:\s*({.*?})',
                r'window\.productDetail\s*=\s*({.*?});',
                r'"skuProducts":\s*(\[.*?\])',
            ]
            
            for pattern in patterns:
                matches = re.findall(pattern, script_content, re.DOTALL)
                for match in matches:
                    try:
                        data = json.loads(match)
                        variations.extend(self.parse_sku_products(data))
                    except:
                        continue
        
        # Also try to find variation data in hidden inputs
        hidden_inputs = soup.find_all('input', {'type': 'hidden'})
        for input_field in hidden_inputs:
            if 'value' in input_field.attrs:
                value = input_field.get('value', '')
                if '{' in value and '}' in value:
                    try:
                        data = json.loads(value)
                        variations.extend(self.parse_sku_products(data))
                    except:
                        try:
                            import html as html_parser
                            data = json.loads(html_parser.unescape(value))
                            variations.extend(self.parse_sku_products(data))
                        except:
                            continue
        
        return variations

    def parse_sku_products(self, data):
        """Parse skuProducts data structure from Alibaba"""
        variations = []
        
        # Navigate through possible data structures
        sku_products = None
        
        if isinstance(data, dict):
            if 'skuProducts' in data:
                sku_products = data['skuProducts']
            elif 'productInfo' in data and 'skuProducts' in data['productInfo']:
                sku_products = data['productInfo']['skuProducts']
            elif 'data' in data and 'skuProducts' in data['data']:
                sku_products = data['data']['skuProducts']
        
        if isinstance(data, list):
            sku_products = data
        
        if not sku_products:
            return variations
        
        for sku in sku_products:
            if isinstance(sku, dict):
                variation = {
                    'sku_id': sku.get('skuId', ''),
                    'price': sku.get('price', ''),
                    'discount_price': sku.get('discountPrice', ''),
                    'quantity': sku.get('quantity', ''),
                    'specs': sku.get('specs', {}),
                    'attributes': sku.get('attributes', {})
                }
                variations.append(variation)
        
        return variations

    def extract_visible_variations(self, html_content):
        """Extract variations from visible HTML elements"""
        soup = BeautifulSoup(html_content, 'html.parser')
        variations = []
        
        # Look for variation buttons or selectors
        variation_selectors = [
            '.sku-item',
            '.variation-item',
            '.sku-attr-item',
            '[class*="sku"]',
            '[class*="variation"]'
        ]
        
        for selector in variation_selectors:
            elements = soup.select(selector)
            for element in elements:
                variation_data = self.parse_variation_element(element)
                if variation_data:
                    variations.append(variation_data)
        
        return variations

    def parse_variation_element(self, element):
        """Parse individual variation element"""
        try:
            # Extract text content
            text = element.get_text(strip=True)
            
            # Look for price in the element
            price_match = re.search(r'[fF]?[\$£€]?(\d+\.?\d*)', text)
            price = price_match.group(1) if price_match else ""
            
            # Extract specifications from text
            voltage_match = re.search(r'(\d+V)', text)
            voltage = voltage_match.group(1) if voltage_match else "52V"
            
            wheel_match = re.search(r'(\d+(?:\.\d+)?\s*inch)', text, re.IGNORECASE)
            wheel_size = wheel_match.group(1) if wheel_match else ""
            
            wattage_match = re.search(r'(\d+W)', text)
            wattage = wattage_match.group(1) if wattage_match else "2000W"
            
            controller_match = re.search(r'(\d+A)', text)
            controller = controller_match.group(1) if controller_match else "40A"
            
            return {
                'description': text,
                'price': price,
                'voltage': voltage,
                'wheel_size': wheel_size,
                'wattage': wattage,
                'controller': controller,
                'element_html': str(element)[:200]  # For debugging
            }
        except Exception as e:
            return None

    def extract_motor_specs(self, description):
        """Extract motor specifications from description"""
        motor_power = "2000W"
        motor_type = "Rear Hub Motor"
        
        if "500W" in description.upper():
            motor_power = "500W"
        elif "1000W" in description.upper():
            motor_power = "1000W"
        elif "1500W" in description.upper():
            motor_power = "1500W"
        elif "3000W" in description.upper():
            motor_power = "3000W"
            
        return motor_power, motor_type

    def extract_controller_specs(self, description):
        """Extract controller specifications from description"""
        controller_amp = "40A"
        controller_type = "Sine Wave"
        
        amp_match = re.search(r'(\d+A)', description)
        if amp_match:
            controller_amp = amp_match.group(1)
            
        if "45A" in description:
            controller_amp = "45A"
        elif "30A" in description:
            controller_amp = "30A"
        elif "50A" in description:
            controller_amp = "50A"
            
        if "Square" in description:
            controller_type = "Square Wave"
            
        return controller_amp, controller_type

    def extract_display_type(self, description):
        """Extract display type from description"""
        if "SW900" in description:
            return "SW900 LCD"
        elif "LCD" in description.upper():
            return "LCD"
        elif "LED" in description.upper():
            return "LED"
        return "LCD"

    def extract_wheel_size(self, description):
        """Extract wheel size from description"""
        wheel_match = re.search(r'(\d+(?:\.\d+)?\s*["\']?)', description)
        if wheel_match:
            size = wheel_match.group(1)
            if '"' not in size and "'" not in size:
                size += '"'
            return size
        return "26\""

    def parse_kit_data(self, html_content):
        """Main function to parse e-bike kit data"""
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Extract product title
        title_element = soup.find('h1', {'class': re.compile('title|subject', re.I)})
        product_title = title_element.get_text().strip() if title_element else "MTX39 E-Bike Conversion Kit"
        
        kits = []
        
        # Try multiple extraction methods
        print("Extracting variations from script data...")
        script_variations = self.extract_variations_from_script(html_content)
        
        print("Extracting visible variations...")
        visible_variations = self.extract_visible_variations(html_content)
        
        # Process script variations
        for i, variation in enumerate(script_variations):
            description = str(variation.get('specs', {}))
            price = variation.get('price') or variation.get('discount_price', '')
            
            motor_power, motor_type = self.extract_motor_specs(description)
            controller_amp, controller_type = self.extract_controller_specs(description)
            display_type = self.extract_display_type(description)
            wheel_size = self.extract_wheel_size(description)
            voltage, battery_capacity = "52V", "N/A"  # Default
            
            kit = {
                'option_id': f"script_{i}",
                'kit_type': f'MTX39 {voltage} Kit',
                'description': description,
                'motor_power': motor_power,
                'motor_type': motor_type,
                'controller_amp': controller_amp,
                'controller_type': controller_type,
                'display_type': display_type,
                'wheel_size': wheel_size,
                'voltage': voltage,
                'battery_capacity': battery_capacity,
                'features': 'Throttle, Pedal Assist, Brake Sensors',
                'price_usd': price,
                'stock_quantity': variation.get('quantity', 'N/A'),
                'in_stock': True
            }
            kits.append(kit)
        
        # Process visible variations
        for i, variation in enumerate(visible_variations):
            if variation and variation.get('price'):
                description = variation['description']
                
                motor_power, motor_type = self.extract_motor_specs(description)
                controller_amp, controller_type = self.extract_controller_specs(description)
                display_type = self.extract_display_type(description)
                wheel_size = variation.get('wheel_size') or self.extract_wheel_size(description)
                voltage = variation.get('voltage') or "52V"
                
                kit = {
                    'option_id': f"visible_{i}",
                    'kit_type': f'MTX39 {voltage} Kit',
                    'description': description,
                    'motor_power': motor_power,
                    'motor_type': motor_type,
                    'controller_amp': controller_amp,
                    'controller_type': controller_type,
                    'display_type': display_type,
                    'wheel_size': wheel_size,
                    'voltage': voltage,
                    'battery_capacity': 'N/A',
                    'features': 'Throttle, Pedal Assist, Brake Sensors',
                    'price_usd': variation['price'],
                    'stock_quantity': 'N/A',
                    'in_stock': True
                }
                kits.append(kit)
        
        # If no variations found, create a base kit
        if not kits:
            base_kit = {
                'option_id': 'base',
                'kit_type': 'Base MTX39 Kit',
                'description': product_title,
                'motor_power': '2000W',
                'motor_type': 'Rear Hub',
                'controller_amp': '40A-45A',
                'controller_type': 'Sine Wave',
                'display_type': 'LCD',
                'wheel_size': '26"',
                'voltage': '52V',
                'battery_capacity': 'Not Included',
                'features': 'Throttle, Pedal Assist, Brake Sensors',
                'price_usd': '128.76',  # Default price from your screenshot
                'stock_quantity': 'N/A',
                'in_stock': True
            }
            kits.append(base_kit)
        
        return kits, product_title

    def export_to_csv(self, kits, filename='mtx39_ebike_kits.csv'):
        """Export kit data to CSV"""
        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = [
                'option_id', 'kit_type', 'description', 'motor_power', 'motor_type', 
                'controller_amp', 'controller_type', 'display_type', 'wheel_size', 
                'voltage', 'battery_capacity', 'features', 'price_usd', 'stock_quantity', 'in_stock'
            ]
            
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            
            for kit in kits:
                writer.writerow(kit)
        
        print(f"Exported {len(kits)} e-bike kit options to {filename}")

    def display_kit_summary(self, kits, product_title):
        """Display a formatted summary of the kits"""
        print(f"\n{'='*80}")
        print(f"E-BIKE KIT EXTRACTION: {product_title}")
        print(f"{'='*80}")
        print(f"Total Kits Found: {len(kits)}")
        print(f"{'='*80}")
        
        for i, kit in enumerate(kits, 1):
            print(f"\n{i}. {kit['kit_type']}")
            print(f"   ID: {kit['option_id']}")
            print(f"   Description: {kit['description'][:100]}...")
            print(f"   Motor: {kit['motor_power']} {kit['motor_type']}")
            print(f"   Controller: {kit['controller_amp']} {kit['controller_type']}")
            print(f"   Display: {kit['display_type']} | Wheel: {kit['wheel_size']}")
            print(f"   Voltage: {kit['voltage']} | Battery: {kit['battery_capacity']}")
            print(f"   Price: ${kit['price_usd']} USD")
            print(f"   Stock: {kit['stock_quantity']} | In Stock: {kit['in_stock']}")
            print(f"   {'-'*60}")

def main():
    extractor = EBikeKitExtractor()
    
    print("MTX39 E-Bike Kit Data Extractor")
    print("-" * 40)
    
    url = "https://www.alibaba.com/product-detail/MTX39-Wheel-52V2000W-40A-45A-Sine_1601252394364.html?spm=a2700.details.you_may_like.3.76614b65QTwy7E"
    
    
    
    html_content = extractor.fetch_page(url)
    
    if html_content:
        kits, product_title = extractor.parse_kit_data(html_content)
        extractor.export_to_csv(kits)
        extractor.display_kit_summary(kits, product_title)
        
        if len(kits) <= 1:
            print("\n⚠️  Only found basic kit information.")
            print("This is likely because Alibaba loads variation data dynamically via JavaScript.")
            print("For complete data, you might need to:")
            print("1. Use browser developer tools to find the API endpoint")
            print("2. Use Selenium for dynamic content loading")
            print("3. Manually inspect the network requests")
    else:
        print("Failed to fetch the page. Please check the URL and try again.")

if __name__ == "__main__":
    main()