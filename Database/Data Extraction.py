import requests 
from selenium import webdriver
from bs4 import BeautifulSoup
import csv
import time

#Setup headless browser
options = webdriver.ChromeOptions()
# options.add_argument("--headless")
driver = webdriver.Chrome(options=options)

driver.get("https://www.chainreactioncycles.com/bike-parts/frames-and-forks")
time.sleep(15)

soup = BeautifulSoup(driver.page_source, 'html.parser')
products = soup.find_all('div', class_='s-productthumbbox')
print(f"Found {len(products)} products")
driver.quit()

#Defining the filename and open CSV file in write mode
filename = 'forks_frames_data.csv'
with open(filename, 'w', newline='', encoding='utf-8') as f:
    #Create a CSV DictWriter to write data into CSV
    fieldnames = ['product_name', 'brand', 'product_size', 'image_url', 'product_price', 'product_link']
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
        image_url = image_url_tag.text.strip() if image_url_tag else 'N/A'

        #Product price
        product_price_tag = product.find('span', class_='CurrencySizeLarge curprice')
        product_price = product_price_tag.text.strip() if product_price_tag else 'N/A'
        #Product link
        product_link_tag = product.find('a', href=True)

        if product_link_tag:
           relative_link = product_link_tag['href']
           relative_link = relative_link.lstrip('/')
           product_link = f"https://www.chainreactioncycles.com/{relative_link}"
        else:
           product_link = 'N/A'
        
        writer.writerow({
                'product_name': product_name,
                'brand': brand,
                'product_size': product_size,
                'image_url': image_url,
                'product_price': product_price,
                'product_link': product_link
            })
                
