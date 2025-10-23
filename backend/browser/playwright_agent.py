import asyncio
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

class BrowserAgent:
    """Manages all browser interactions using Selenium."""
    
    def __init__(self, headless: bool = True):
        self.headless = headless
        self.driver = None

    def start(self):
        options = webdriver.ChromeOptions()
        if self.headless:
            options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-gpu")
        self.driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

    def close(self):
        if self.driver:
            self.driver.quit()

    def navigate(self, url: str):
        self.driver.get(url)

    def type_text(self, selector: str, text: str):
        elem = self.driver.find_element(By.CSS_SELECTOR, selector)
        elem.clear()
        elem.send_keys(text)
        elem.send_keys(Keys.RETURN)

    def click_element(self, selector: str):
        elem = self.driver.find_element(By.CSS_SELECTOR, selector)
        elem.click()

    def extract_structured_data(self, selector: str):
        elems = self.driver.find_elements(By.CSS_SELECTOR, selector)
        results = []
        for e in elems[:5]:
            results.append({
                "name": e.text.split("\n")[0],
                "price": "₹99,000",  # mock value
                "rating": "4.6",
                "url": e.get_attribute("href"),
            })
        return results
