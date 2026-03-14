import requests
from selenium import webdriver
from bs4 import BeautifulSoup
import csv
import time
import os

# Setup headless browser
options = webdriver.ChromeOptions()
#options.add_argument("--headless") 
driver = webdriver.Chrome(options=options)

driver.get("https://www.chainreactioncycles.com/bikes/mountain-bikes#dcp=1&dppp=60&OrderBy=rank&Filter=3111_12247159%5EHydraulic%20Disc%2CMechanical%20Disc%7C1199_8440230%5EHardtail%20Bikes%7C318_8440231%5EM%2CL%2CXL%7C3018_12247159%5EAluminium")
time.sleep(15)

soup = BeautifulSoup(driver.page_source, 'html.parser')
products = soup.find_all('div', class_='s-productthumbbox')
print(f"Found {len(products)} products")
driver.quit()

# Create folder to store images
os.makedirs("product_images", exist_ok=True)

# CSV file
filename = 'frames.csv'
with open(filename, 'w', newline='', encoding='utf-8') as f:
    #Create a CSV DictWriter to write data into CSV
    fieldnames = ['product_name', 'brand', 'product_size', 'image_url', 'product_price', 'product_link']
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()

    for idx, product in enumerate(products, start=1):
        # Product name
        product_name_tag = product.find('span', class_='productdescriptionname')
        product_name = product_name_tag.text.strip() if product_name_tag else 'N/A'

        # Product brand
        brand_tag = product.find('span', class_='brandWrapTitle')
        brand = brand_tag.text.strip() if brand_tag else 'N/A'

        # Product size
        product_size_tag = product.find('span', class_='sizeDetail')
        product_size = product_size_tag.text.strip() if product_size_tag else 'N/A'

        # Product image
        image_url_tag = product.find('img', class_='rtimg MainImage img-responsive')
        image_url = image_url_tag['src'] if image_url_tag else None

        if image_url:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0 Safari/537.36"
            }
            try:
                response = requests.get(image_url, headers=headers, timeout=10)
                if response.status_code == 200:
                    # Save image with unique filename
                    filename_img = f"product_images/{idx}_{os.path.basename(image_url)}"
                    with open(filename_img, "wb") as img_file:
                        img_file.write(response.content)
                    print(f"[{idx}] Image downloaded successfully: {filename_img}")
                else:
                    print(f"[{idx}] Failed to download image: Status {response.status_code}")
            except Exception as e:
                print(f"[{idx}] Error downloading image: {e}")
        else:
            print(f"[{idx}] No image found for this product")

        # Product price
        product_price_tag = product.find('div', class_='s-largered')
        product_price = product_price_tag.text.strip() if product_price_tag else 'N/A'

        # Product link
        product_link_tag = product.find('a', href=True)
        if product_link_tag:
            relative_link = product_link_tag['href'].lstrip('/')
            product_link = f"https://www.chainreactioncycles.com/{relative_link}"
        else:
            product_link = 'N/A'

        # Write row
        writer.writerow({
            'product_name': product_name,
            'brand': brand,
            'product_size': product_size,
            'image_url': image_url,
            'product_price': product_price,
            'product_link': product_link
        })
