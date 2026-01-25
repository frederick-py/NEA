import requests 
from selenium import webdriver
from bs4 import BeautifulSoup
import csv
import time

#Setup headless browser
options = webdriver.ChromeOptions()
# options.add_argument("--headless")
driver = webdriver.Chrome(options=options)

driver.get("https://www.chainreactioncycles.com/bikes/mountain-bikes/hardtail-mountain-bikes#dcp=1&dppp=60&OrderBy=rank&Filter=1199_8440230%5EHardtail%20Bikes%7C318_8440231%5EL%2CXL%2C2XL%7C3018_12247159%5EAluminium")
time.sleep(15)

soup = BeautifulSoup(driver.page_source, 'html.parser')
products = soup.find_all('div', class_='s-productthumbbox')
print(f"Found {len(products)} products")
driver.quit()

#Defining the filename and open CSV file in write mode
filename = 'forks_frames_data.csv'
with open(filename, 'w', newline='', encoding='utf-8') as f:
    #Create a CSV DictWriter to write data into CSV
    fieldnames = ['product_name', 'brand', 'image_url', 'product_price', 'product_link']
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
   
    #For loop that iterates over each product block
    for product in products:
        #Product name
        product_name_tag = product.find('span', class_='productdescriptionname')
        product_name = product_name_tag.text.strip() if product_name_tag else 'N/A'
    
        #Product brand
        brand_tag = product.find('span', class_='brandWrapTitle')
        brand = brand_tag.text.strip() if brand_tag else 'N/A'

        #Product size
        product_size_tag = product.find('span', class_='sizeDetail')
        product_size = product_size_tag.text.strip() if product_size_tag else 'N/A'

        #Product image
        image_url_tag = product.find('img', class_='rtimg MainImage img-responsive')
        image_url = image_url_tag['src'] if image_url_tag and 'src' in image_url_tag.attrs else 'N/A'

        #Product price
        product_price_tag = product.find('span', class_='CurrencySizeLarge curprice')
        if not product_price_tag:
            # Try alternative price selectors
            product_price_tag = product.find('span', class_='CurrencySizeLarge')
        if not product_price_tag:
            product_price_tag = product.find('span', class_='curprice')
        if not product_price_tag:
            # Try finding any span with price-related class
            product_price_tag = product.find('span', attrs={'class': lambda x: x and 'price' in x.lower()})
        
        product_price = product_price_tag.text.strip() if product_price_tag else 'N/A'
        
        #Product link
        product_link_tag = product.find('a', href=True)
        if product_link_tag:
           relative_link = product_link_tag['href'].strip()
           
           # Remove anchor/hash fragments (everything after #)
           if '#' in relative_link:
               relative_link = relative_link.split('#')[0]
           
           # Check if it's already a full URL
           if relative_link.startswith('http://') or relative_link.startswith('https://'):
               product_link = relative_link.strip()
           else:
               # Remove leading slash and construct full URL
               relative_link = relative_link.lstrip('/')
               product_link = f"https://www.chainreactioncycles.com/{relative_link}".strip()
           
           print(f"Product: {product_name[:40]}, Link: {product_link[:60]}")
        else:
           product_link = 'N/A'
           print(f"No link found for: {product_name}")
        
        writer.writerow({
                'product_name': product_name,
                'brand': brand,

                'image_url': image_url,
                'product_price': product_price,
                'product_link': product_link
            })

