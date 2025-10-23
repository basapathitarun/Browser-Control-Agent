"""
Browser Controller - Handles all browser automation via Playwright
"""
import asyncio
from typing import Dict, Any, List, Optional
from playwright.async_api import async_playwright, Browser, Page, TimeoutError
import json

import logging

class BrowserController:
    """
    Handles browser automation using Playwright
    Provides stable, robust interactions with proper waits and error handling
    """
    
    def __init__(self, headless: bool = True):
        self.headless = headless
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        self._initialized = False
        
    async def _initialize(self):
        """Initialize browser if not already done"""
        if not self._initialized:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(
                headless=self.headless,
                args=['--no-sandbox', '--disable-setuid-sandbox']
            )
            context = await self.browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            )
            self.page = await context.new_page()
            self._initialized = True
            logging.info("Browser initialized")
    
    async def navigate(self, url: str, timeout: int = 30000) -> Dict[str, Any]:
        """Navigate to a URL with proper waiting"""
        await self._initialize()
        
        try:
            logging.info(f"Navigating to {url}")
            response = await self.page.goto(url, wait_until="domcontentloaded", timeout=timeout)
            
            # Additional wait for network to be mostly idle
            await self.page.wait_for_load_state("networkidle", timeout=10000)
            
            return {
                "url": self.page.url,
                "title": await self.page.title(),
                "status": response.status if response else None
            }
        except TimeoutError:
            logging.warning(f"Timeout navigating to {url}, but continuing")
            return {
                "url": self.page.url,
                "title": await self.page.title(),
                "status": "timeout"
            }
        except Exception as e:
            logging.error(f"Error navigating to {url}: {e}")
            raise
    
    async def wait_for(self, condition: str, timeout: int = 10000):
        """Wait for various conditions"""
        await self._initialize()
        
        if condition == "networkIdle":
            await self.page.wait_for_load_state("networkidle", timeout=timeout)
        elif condition == "domReady":
            await self.page.wait_for_load_state("domcontentloaded", timeout=timeout)
        elif condition.startswith("selector:"):
            selector = condition.split(":", 1)[1]
            await self.page.wait_for_selector(selector, timeout=timeout)
        else:
            await asyncio.sleep(1)  # Default wait
    
    async def click(self, selector: str, timeout: int = 10000) -> Dict[str, Any]:
        """Click an element with retries and smart waiting"""
        await self._initialize()
        
        try:
            # Try multiple selector strategies
            selectors_to_try = [
                selector,
                f"text={selector}" if not selector.startswith(("text=", "//", "[", "#", ".")) else None,
                f"button:has-text('{selector}')" if not selector.startswith(("button", "//", "[")) else None
            ]
            
            clicked = False
            for sel in selectors_to_try:
                if sel is None:
                    continue
                try:
                    await self.page.click(sel, timeout=timeout)
                    clicked = True
                    logging.info(f"Clicked: {sel}")
                    break
                except:
                    continue
            
            if not clicked:
                raise Exception(f"Could not click selector: {selector}")
            
            # Wait a bit for any navigation or updates
            await asyncio.sleep(0.5)
            
            return {"selector": selector, "action": "clicked"}
        except Exception as e:
            logging.error(f"Error clicking {selector}: {e}")
            raise
    
    async def type_text(self, selector: str, text: str, timeout: int = 10000) -> Dict[str, Any]:
        """Type text into an input field"""
        await self._initialize()
        
        try:
            await self.page.fill(selector, text, timeout=timeout)
            logging.info(f"Typed '{text}' into {selector}")
            
            return {"selector": selector, "value": text, "action": "typed"}
        except Exception as e:
            logging.error(f"Error typing into {selector}: {e}")
            raise
    
    async def extract_data(
        self,
        selector: str = "body",
        data_type: str = "text"
    ) -> Dict[str, Any]:
        """Extract structured data from the page"""
        await self._initialize()
        
        if data_type == "products":
            return await self._extract_products()
        elif data_type == "places":
            return await self._extract_places()
        elif data_type == "form_fields":
            return await self._extract_form_fields()
        else:
            # Generic text extraction
            element = await self.page.query_selector(selector)
            if element:
                text = await element.text_content()
                return {"text": text}
            return {"text": ""}
    
    async def _extract_products(self) -> Dict[str, Any]:
        """Extract product information from e-commerce sites"""
        try:
            # Generic product extraction that works on multiple sites
            products = await self.page.evaluate("""
                () => {
                    const items = [];
                    
                    // Try common product selectors
                    const selectors = [
                        'div[data-id]',  // Flipkart
                        '[data-component-type="s-search-result"]',  // Amazon
                        '.product-card',
                        '.product-item',
                        'article'
                    ];
                    
                    let elements = [];
                    for (const sel of selectors) {
                        elements = Array.from(document.querySelectorAll(sel));
                        if (elements.length > 0) break;
                    }
                    
                    elements.slice(0, 3).forEach(el => {
                        const nameEl = el.querySelector('a[title], h2, h3, .product-title, [class*="title"]');
                        const priceEl = el.querySelector('[class*="price"], .price, [class*="Price"]');
                        const ratingEl = el.querySelector('[class*="rating"], .rating, [class*="Rating"]');
                        const linkEl = el.querySelector('a[href]');
                        
                        if (nameEl || priceEl) {
                            items.push({
                                name: nameEl?.textContent?.trim() || 'Product',
                                price: priceEl?.textContent?.trim() || 'N/A',
                                rating: ratingEl?.textContent?.trim() || 'N/A',
                                url: linkEl?.href || ''
                            });
                        }
                    });
                    
                    return items;
                }
            """)
            
            logging.info(f"Extracted {len(products)} products")
            
            return {
                "count": len(products),
                "items": products
            }
        except Exception as e:
            logging.error(f"Error extracting products: {e}")
            return {"count": 0, "items": []}
    
    async def _extract_places(self) -> Dict[str, Any]:
        """Extract place information from maps or review sites"""
        try:
            places = await self.page.evaluate("""
                () => {
                    const items = [];
                    
                    // Google Maps selectors
                    const placeElements = document.querySelectorAll('[role="article"], .place-card, [class*="result"]');
                    
                    Array.from(placeElements).slice(0, 3).forEach(el => {
                        const nameEl = el.querySelector('h2, h3, [class*="title"], [class*="name"]');
                        const ratingEl = el.querySelector('[class*="rating"], [aria-label*="stars"]');
                        const addressEl = el.querySelector('[class*="address"], [class*="location"]');
                        
                        if (nameEl) {
                            items.push({
                                name: nameEl.textContent.trim(),
                                rating: ratingEl?.textContent?.trim() || 'N/A',
                                address: addressEl?.textContent?.trim() || 'N/A'
                            });
                        }
                    });
                    
                    return items;
                }
            """)
            
            logging.info(f"Extracted {len(places)} places")
            
            return {
                "count": len(places),
                "items": places
            }
        except Exception as e:
            logging.error(f"Error extracting places: {e}")
            return {"count": 0, "items": []}
    
    async def _extract_form_fields(self) -> Dict[str, Any]:
        """Extract form field information"""
        try:
            fields = await self.page.evaluate("""
                () => {
                    const inputs = document.querySelectorAll('input, textarea, select');
                    return Array.from(inputs).map(input => ({
                        type: input.type || input.tagName.toLowerCase(),
                        name: input.name,
                        id: input.id,
                        placeholder: input.placeholder,
                        required: input.required
                    }));
                }
            """)
            
            return {"fields": fields}
        except Exception as e:
            logging.error(f"Error extracting form fields: {e}")
            return {"fields": []}
    
    async def apply_filter(self, filter_type: str, value: str):
        """Apply filters on e-commerce or search pages"""
        await self._initialize()
        
        try:
            if filter_type == "price":
                # Try to find and interact with price filter
                await self.page.click('text=/price/i', timeout=5000)
                await asyncio.sleep(0.5)
            elif filter_type == "rating":
                # Try to find and click rating filter
                await self.page.click(f'text=/{value}/i', timeout=5000)
                await asyncio.sleep(0.5)
            
            logging.info(f"Applied {filter_type} filter: {value}")
        except Exception as e:
            logging.warning(f"Could not apply filter {filter_type}: {e}")
    
    async def scroll(self, direction: str = "down", amount: int = 500):
        """Scroll the page"""
        await self._initialize()
        
        if direction == "down":
            await self.page.evaluate(f"window.scrollBy(0, {amount})")
        elif direction == "up":
            await self.page.evaluate(f"window.scrollBy(0, -{amount})")
        
        await asyncio.sleep(0.3)
    
    async def get_title(self) -> str:
        """Get current page title"""
        if self.page:
            return await self.page.title()
        return ""
    
    async def get_url(self) -> str:
        """Get current page URL"""
        if self.page:
            return self.page.url
        return ""
    
    async def close(self):
        """Close browser and cleanup"""
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        self._initialized = False
        logging.info("Browser closed")