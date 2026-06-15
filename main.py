import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
import time
import Levenshtein

# URLs for different sources
URLs = {
    'daraz': "https://www.daraz.com.np/smartphones/oppo/?from=sideFilters",
    'hukut': "https://hukut.com/mobile-phones/oppo",
    'onlinesaathi': 'https://onlinesaathi.com/mobiles/oppo'
}

# Function to scrape data from Daraz using Selenium
def scrape_daraz():
    chrome_options = Options()
    chrome_options.add_argument('--ignore-ssl-errors=yes')
    chrome_options.add_argument('--ignore-certificate-errors')
    driver = webdriver.Chrome(options=chrome_options)
    
    driver.get(URLs['daraz'])
    products = []
    
    try:
        while True:
            html_content = driver.page_source
            soup = BeautifulSoup(html_content, 'html.parser')
            product_elements = soup.find_all('div', class_="description--H8JN9")

            for product in product_elements:
                try:
                    product_name = product.find('div', class_='title-wrapper--IaQ0m').text.strip()
                    product_price = product.find('span', class_='currency--GVKjl').text.strip()
                    print(f"Raw Daraz Price: {product_price}")  # Debugging line
                    products.append((product_name, product_price, 'Daraz', URLs['daraz']))
                except Exception as e:
                    print(f"Error extracting product data from Daraz: {e}")

            try:
                next_button = driver.find_element(By.CSS_SELECTOR, 'li.ant-pagination-next')
                if 'ant-pagination-disabled' in next_button.get_attribute('class'):
                    break
                driver.execute_script("arguments[0].click();", next_button)
                time.sleep(5)
            except Exception:
                break
    except Exception as e:
        print(f"Error: {e}")
    finally:
        driver.quit()
    
    return products

# Function to scrape data from Hukut
def scrape_hukut():
    response = requests.get(URLs['hukut'])
    soup = BeautifulSoup(response.text, 'html.parser')
    
    products = []
    product_elements = soup.find_all('a', class_='text-blue dark:text-yellow')
    price_elements = soup.find_all('div', class_='font-semibold text-tiny xs:text-base md:text-[22px] my-12 dark:text-white listview:d-none')
    
    for product, price in zip(product_elements, price_elements):
        name = product.text.strip()
        price_text = price.text.strip()
        print(f"Raw Hukut Price: {price_text}")  # Debugging line
        products.append((name, price_text, 'Hukut', URLs['hukut']))
    
    return products

# Function to scrape data from Onlinesaathi
def scrape_onlinesaathi():
    response = requests.get(URLs['onlinesaathi'])
    response.raise_for_status()
    soup = BeautifulSoup(response.text, 'html.parser')
    
    products = []
    product_elements = soup.select('span.prd-name')
    price_elements = soup.select('span.prd-price')
    
    for product, price in zip(product_elements, price_elements):
        title = product.get_text(strip=True)
        main_price = price.find(text=True, recursive=False).strip()
        print(f"Raw Onlinesaathi Price: {main_price}")  # Debugging line
        products.append((title, main_price, 'Onlinesaathi', URLs['onlinesaathi']))
    
    return products

# Function to normalize and compare prices
def normalize_price(price_text):
    if not price_text:
        return float('inf')  # Handle missing prices
    
    # Remove common currency symbols and unwanted characters
    prefixes = ['₹', 'Rs ', 'रु ', '₹ ', '₹', 'रु']  # List of possible prefixes
    for prefix in prefixes:
        if price_text.startswith(prefix):
            price_text = price_text[len(prefix):]
            break
    
    # Remove commas and extra spaces
    price_text = price_text.replace(',', '').strip()
    
    try:
        return float(price_text)
    except ValueError:
        print(f"Error normalizing price: {price_text}")  # Debugging line
        return float('inf')  # Return a large number if the price is invalid

# Function to find the product with the highest Levenshtein similarity
def find_closest_match(query, products):
    similarities = [Levenshtein.ratio(query.lower(), product[0].lower()) for product in products]
    closest_index = similarities.index(max(similarities))
    return products[closest_index]

# Main function to combine all data, find the closest match, and recommend the cheapest product
def main():
    all_products = []
    
    # Scrape data from all sources
    all_products.extend(scrape_daraz())
    all_products.extend(scrape_hukut())
    all_products.extend(scrape_onlinesaathi())
    
    # Normalize prices for comparison
    all_products = [(name, normalize_price(price), site, url) for name, price, site, url in all_products]
    
    # Prompt user for product query
    user_query = input("Enter the product you're looking for: ").strip()
    
    # Find the closest match
    closest_match = find_closest_match(user_query, all_products)
    
    if closest_match:
        name, price, site, url = closest_match
        if price == float('inf'):
            print(f"The closest match to '{user_query}' is '{name}' from {site}, but the price information is not available.")
        else:
            print(f"The closest match to '{user_query}' is '{name}' from {site} with a price of ₹{price:.2f}.")
            print(f"You can visit {site} here: {url}")  # Prompt user with the URL
    else:
        print("No matching products found or an error occurred.")

if __name__ == "__main__":
    main()
