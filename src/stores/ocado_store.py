"""
Ocado store automation using Playwright.
Handles product search, cart management, and order placement.
"""

import logging
import json
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from playwright.sync_api import Page, BrowserContext
from src.stores.playwright_manager import PlaywrightManager

logger = logging.getLogger(__name__)


class OcadoStore:
    """Handles automated shopping on Ocado."""

    # Cache file for persistent learning across sessions
    CACHE_FILE = Path("data/sessions/ocado_selector_cache.json")

    def __init__(self, playwright_manager: PlaywrightManager):
        """
        Initialize Ocado store automation.

        Args:
            playwright_manager: Configured PlaywrightManager instance
        """
        self.pm = playwright_manager
        self.base_url = "https://www.ocado.com"
        self.store_name = "ocado"

        # Learning: remember which selector worked last time
        self._last_successful_search_selector = self._load_learned_selector()

    def _load_learned_selector(self) -> Optional[str]:
        """Load the last successful selector from cache file."""
        try:
            if self.CACHE_FILE.exists():
                with open(self.CACHE_FILE, 'r') as f:
                    cache = json.load(f)
                    selector = cache.get('search_selector')
                    if selector:
                        logger.info(f"Loaded learned selector from previous session: {selector}")
                        return selector
        except Exception as e:
            logger.debug(f"Could not load selector cache: {e}")
        return None

    def _save_learned_selector(self, selector: str):
        """Save the successful selector to cache file for next session."""
        try:
            self.CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
            cache = {'search_selector': selector}
            with open(self.CACHE_FILE, 'w') as f:
                json.dump(cache, f)
            logger.debug(f"Saved learned selector to cache: {selector}")
        except Exception as e:
            logger.debug(f"Could not save selector cache: {e}")

    def search_product(self, page: Page, product_name: str, max_results: int = 5) -> List[Dict]:
        """
        Search for a product and return results.

        Args:
            page: Playwright page object
            product_name: Name of product to search for
            max_results: Maximum number of results to return

        Returns:
            List of product dictionaries with keys: name, price, product_id, image_url
        """
        logger.info(f"Searching for product: {product_name}")

        try:
            # Navigate to homepage if not already there
            if not page.url.startswith(self.base_url):
                logger.info(f"Navigating to {self.base_url}")
                page.goto(self.base_url, wait_until="domcontentloaded")
                self.pm.human_delay(2000, 3000)

            # Wait for page to be fully loaded
            page.wait_for_load_state("networkidle", timeout=10000)

            # Try multiple search box selectors (visible ones only)
            search_selectors = [
                'input[type="search"]:visible',
                'input[placeholder*="Search"]:visible',
                'input[name="search"]:visible',
                '#findText',
                'header input[type="text"]',
                '.search-input',
            ]

            search_box = None
            successful_selector = None

            # Try last successful selector first (learning from past success)
            if self._last_successful_search_selector:
                try:
                    logger.info(f"Trying last successful selector: {self._last_successful_search_selector}")
                    search_box = page.wait_for_selector(
                        self._last_successful_search_selector,
                        state="visible",
                        timeout=3000
                    )
                    if search_box:
                        successful_selector = self._last_successful_search_selector
                        logger.info(f"✓ Last successful selector worked again!")
                except Exception as e:
                    logger.info(f"Last successful selector failed, trying all selectors...")
                    search_box = None

            # If last successful didn't work, try all selectors
            if not search_box:
                for selector in search_selectors:
                    try:
                        logger.info(f"Trying search selector: {selector}")
                        search_box = page.wait_for_selector(selector, state="visible", timeout=3000)
                        if search_box:
                            successful_selector = selector
                            logger.info(f"Found visible search box with selector: {selector}")
                            break
                    except Exception as e:
                        logger.debug(f"Selector {selector} failed: {e}")
                        continue

            if not search_box:
                logger.error("Could not find visible search box")
                return []

            # Remember this selector for next time (in memory and on disk)
            if successful_selector:
                self._last_successful_search_selector = successful_selector
                self._save_learned_selector(successful_selector)
                logger.info(f"Remembered successful selector for future searches")

            # Fill search box
            logger.info(f"Filling search box with: {product_name}")
            search_box.fill(product_name)
            self.pm.human_delay(500, 1000)

            # Submit search
            logger.info("Submitting search")
            search_box.press("Enter")
            self.pm.human_delay(2000, 3000)

            # Wait for results to load
            page.wait_for_load_state("networkidle", timeout=10000)

            # Scroll down to trigger lazy-loaded images
            logger.info("Scrolling page to trigger lazy-loaded images...")
            try:
                # Scroll down in steps to trigger lazy loading
                page.evaluate("""
                    () => {
                        window.scrollTo(0, 500);
                    }
                """)
                self.pm.human_delay(500, 1000)

                page.evaluate("""
                    () => {
                        window.scrollTo(0, 1000);
                    }
                """)
                self.pm.human_delay(500, 1000)

                # Scroll back to top
                page.evaluate("() => window.scrollTo(0, 0)")
                self.pm.human_delay(500, 1000)

                # Wait for images to load
                page.wait_for_load_state("networkidle", timeout=5000)
            except Exception as e:
                logger.warning(f"Error during scroll: {e}")

            # Debug: Save page HTML and screenshot to inspect structure
            try:
                html_content = page.content()
                with open('/tmp/ocado_search_debug.html', 'w', encoding='utf-8') as f:
                    f.write(html_content)
                logger.info("Saved page HTML to /tmp/ocado_search_debug.html for debugging")

                # Take screenshot
                page.screenshot(path='/tmp/ocado_search_debug.png', full_page=True)
                logger.info("Saved screenshot to /tmp/ocado_search_debug.png")
            except Exception as e:
                logger.warning(f"Could not save debug files: {e}")

            # Extract product information from search results
            products = []
            seen_titles = set()

            # Find product images (reliable way to find products)
            logger.info("Looking for product images...")
            product_images = page.query_selector_all('img[data-test="lazy-load-image"]')
            logger.info(f"Found {len(product_images)} product images")

            # Extract product data starting from each image
            for img_el in product_images:
                try:
                    # Use JavaScript to traverse up from image to find product container
                    product_data = img_el.evaluate("""
                        imgEl => {
                            // Walk up to find the product container
                            let container = imgEl;
                            for (let i = 0; i < 10; i++) {
                                container = container.parentElement;
                                if (!container) break;

                                // Look for price and title in this container
                                const priceEl = container.querySelector('[data-test*="price"]');
                                const titleEl = container.querySelector('[class*="title"], h1, h2, h3, h4, h5, h6');

                                if (priceEl && titleEl && titleEl.textContent.length > 5) {
                                    // Found valid product container
                                    const title = titleEl.textContent.trim();
                                    const priceText = priceEl.textContent.trim();

                                    // Extract numeric price
                                    const priceMatch = priceText.match(/£([0-9.]+)/);
                                    const price = priceMatch ? priceMatch[1] : null;

                                    // Get product ID from link
                                    const link = container.querySelector('a[href*="/products/"]');
                                    let productId = null;
                                    if (link) {
                                        const href = link.getAttribute('href');
                                        if (href) {
                                            const parts = href.split('/');
                                            productId = parts[parts.length - 1] || parts[parts.length - 2];
                                        }
                                    }

                                    // Get image URL from the img element we started with
                                    let imageUrl = imgEl.getAttribute('src');
                                    if (!imageUrl || !imageUrl.includes('images-v3')) {
                                        // Try srcset
                                        const srcset = imgEl.getAttribute('srcset');
                                        if (srcset && srcset.includes('images-v3')) {
                                            const match = srcset.match(/https:\\/\\/[^\\s,]+images-v3[^\\s,]+/);
                                            if (match) {
                                                imageUrl = match[0];
                                            }
                                        }
                                    }

                                    if (title && price && imageUrl) {
                                        return {
                                            name: title,
                                            price: price,
                                            product_id: productId || 'unknown',
                                            image_url: imageUrl
                                        };
                                    }
                                }
                            }
                            return null;
                        }
                    """)

                    if product_data and product_data['name'] not in seen_titles:
                        seen_titles.add(product_data['name'])
                        products.append(product_data)
                        logger.info(f"Extracted: {product_data['name']} - £{product_data['price']}")
                        logger.info(f"  Image URL: {product_data.get('image_url', 'None')}")

                        # Stop if we have enough results
                        if len(products) >= max_results:
                            break

                except Exception as e:
                    logger.warning(f"Error extracting product data: {e}")
                    continue

            logger.info(f"Found {len(products)} products for '{product_name}'")
            return products

        except Exception as e:
            logger.error(f"Error searching for product '{product_name}': {e}")
            return []

    def _extract_product_data(self, element) -> Optional[Dict]:
        """
        Extract product data from a product element.

        Args:
            element: Playwright ElementHandle for product

        Returns:
            Dictionary with product data or None if extraction fails
        """
        try:
            # Product name
            name_selectors = [
                'h4[data-test="product-tile-title"]',
                'h3',
                '.fop-title',
                '[data-test="product-tile-title"]'
            ]
            name = None
            for selector in name_selectors:
                name_elem = element.query_selector(selector)
                if name_elem:
                    name = name_elem.inner_text().strip()
                    break

            # Price
            price_selectors = [
                '[data-test="product-tile-price"]',
                '.fop-price',
                '.price'
            ]
            price = None
            for selector in price_selectors:
                price_elem = element.query_selector(selector)
                if price_elem:
                    price_text = price_elem.inner_text().strip()
                    # Extract numeric price (e.g., "£3.50" -> "3.50")
                    price = price_text.replace('£', '').replace('p', '').strip()
                    break

            # Product ID (from data attributes or URL)
            product_id = None
            product_id_attrs = ['data-product-id', 'data-sku', 'id']
            for attr in product_id_attrs:
                product_id = element.get_attribute(attr)
                if product_id:
                    break

            # If no ID found, try to extract from link
            if not product_id:
                link = element.query_selector('a[href*="/products/"]')
                if link:
                    href = link.get_attribute('href')
                    # Extract product ID from URL like /products/product-name-123456
                    if href:
                        parts = href.split('/')
                        if len(parts) > 0:
                            product_id = parts[-1]

            # Image URL
            image_url = None
            img = element.query_selector('img')
            if img:
                image_url = img.get_attribute('src')

            if name and price:
                return {
                    'name': name,
                    'price': price,
                    'product_id': product_id or 'unknown',
                    'image_url': image_url
                }

            return None

        except Exception as e:
            logger.warning(f"Error extracting product data: {e}")
            return None

    def add_to_cart(self, page: Page, product_name: str, quantity: int = 1, products: list = None) -> bool:
        """
        Search for a product and add it to the cart.

        Args:
            page: Playwright page object
            product_name: Name of product to add
            quantity: Quantity to add (default: 1)
            products: Optional pre-searched products list (avoids double search)

        Returns:
            True if successfully added, False otherwise
        """
        logger.info(f"Adding to cart: {product_name} (qty: {quantity})")

        try:
            # Use provided products or search for them
            if products is None:
                logger.info(f"Searching for: {product_name}")
                products = self.search_product(page, product_name, max_results=3)
            else:
                logger.info(f"Using pre-searched products ({len(products)} options)")

            if not products:
                logger.error(f"Could not find product: {product_name}")
                return False

            # Use the first result (best match)
            product = products[0]
            logger.info(f"Selected product: {product['name']} - £{product['price']}")

            # If we're not on a search results page, search again to get there
            current_url = page.url
            if 'search?q=' not in current_url:
                logger.info(f"Not on search page (URL: {current_url}), searching again...")
                # Navigate to homepage first
                page.goto(self.base_url, wait_until="domcontentloaded")
                self.pm.human_delay(1000, 2000)

                # Search for the product
                search_selectors = [
                    'input[type="search"]:visible',
                    'input[placeholder*="Search"]:visible',
                    'header input[type="text"]',
                ]

                search_box = None
                for selector in search_selectors:
                    try:
                        search_box = page.wait_for_selector(selector, state="visible", timeout=3000)
                        if search_box:
                            break
                    except:
                        continue

                if search_box:
                    search_box.fill(product_name)
                    self.pm.human_delay(500, 1000)
                    search_box.press("Enter")
                    self.pm.human_delay(2000, 3000)
                    page.wait_for_load_state("networkidle", timeout=10000)
                else:
                    logger.error("Could not find search box")
                    return False

            # Make sure page is fully loaded and we're on the right search page
            page.wait_for_load_state("networkidle", timeout=10000)
            self.pm.human_delay(1000, 2000)

            # Verify we're searching for the right product (check URL)
            current_search_url = page.url
            expected_search_term = product_name.lower().replace(' ', '%20')
            if expected_search_term not in current_search_url.lower():
                logger.warning(f"Search URL doesn't match product. Expected '{product_name}' in URL: {current_search_url}")
                # Try searching again
                search_box = None
                for selector in ['input[type="search"]:visible', 'header input[type="text"]']:
                    try:
                        search_box = page.wait_for_selector(selector, state="visible", timeout=3000)
                        if search_box:
                            break
                    except:
                        continue

                if search_box:
                    search_box.fill(product_name)
                    self.pm.human_delay(500, 1000)
                    search_box.press("Enter")
                    self.pm.human_delay(2000, 3000)
                    page.wait_for_load_state("networkidle", timeout=10000)

            # Strategy: Use product price AND name to find the exact product and click its add button
            logger.info("Looking for Add button for this specific product...")
            target_price = product['price']
            target_name = product['name'][:50]  # First 50 chars to match

            # Use JavaScript to find and click the add button
            click_result = page.evaluate("""
                ({targetPrice, targetName}) => {
                    // Find all buttons on the page
                    const buttons = document.querySelectorAll('button');

                    console.log('Looking for Add button for:', targetName);
                    console.log('With price: £' + targetPrice);
                    console.log('Total buttons found:', buttons.length);

                    for (const button of buttons) {
                        const buttonText = button.textContent?.toLowerCase() || '';
                        const ariaLabel = button.getAttribute('aria-label')?.toLowerCase() || '';

                        // Check if this is an "Add" button
                        if (buttonText.includes('add') || ariaLabel.includes('add')) {
                            // Check if it's near our product by looking at nearby text
                            let parent = button;
                            for (let i = 0; i < 10; i++) {
                                parent = parent.parentElement;
                                if (!parent) break;

                                const parentText = parent.textContent || '';
                                // Check if this container has BOTH our price AND part of the name
                                if (parentText.includes('£' + targetPrice)) {
                                    // Verify it's the right product by checking name too
                                    const nameWords = targetName.toLowerCase().split(' ').filter(w => w.length > 3);
                                    const matchedWords = nameWords.filter(word => parentText.toLowerCase().includes(word));

                                    if (matchedWords.length > 0 || nameWords.length === 0) {
                                        console.log('Found matching product with price £' + targetPrice);
                                        button.scrollIntoView();
                                        button.click();
                                        return { success: true, method: 'price_match' };
                                    }
                                }
                            }
                        }
                    }

                    return { success: false, method: 'none', buttons_count: buttons.length };
                }
            """, {"targetPrice": target_price, "targetName": target_name})

            logger.info(f"Click result: {click_result}")

            if click_result and click_result.get('success'):
                logger.info(f"✅ Clicked add button using method: {click_result.get('method')}")
                self.pm.human_delay(2000, 3000)

                # Handle quantity if > 1
                if quantity > 1:
                    logger.info(f"Adjusting quantity to {quantity}")
                    try:
                        qty_input = page.wait_for_selector('input[type="number"]', timeout=3000)
                        if qty_input:
                            qty_input.fill(str(quantity))
                            self.pm.human_delay(500, 1000)
                    except:
                        logger.warning("Could not adjust quantity")

                logger.info(f"✅ Added to cart: {product['name']}")
                return True
            else:
                logger.error(f"Failed to find/click add button - result: {click_result}")
                return False

        except Exception as e:
            logger.error(f"Error adding product to cart: {e}")
            return False

    def view_cart(self, page: Page) -> Dict:
        """
        Navigate to cart and return cart summary.

        Args:
            page: Playwright page object

        Returns:
            Dictionary with cart info: items, subtotal, delivery_fee, total
        """
        logger.info("Viewing cart")

        try:
            # Navigate to trolley - try multiple URL patterns
            cart_urls = [
                f"{self.base_url}/webshop/trolley",
                f"{self.base_url}/trolley",
                f"{self.base_url}/basket"
            ]

            # Try to find the cart icon/link and click it instead of direct navigation
            logger.info("Looking for cart/trolley link...")
            cart_link_selectors = [
                'a[href*="trolley"]',
                'a[href*="basket"]',
                '[data-test="trolley"]',
                '[aria-label*="trolley"]',
                '[aria-label*="basket"]'
            ]

            navigated = False
            for selector in cart_link_selectors:
                try:
                    cart_link = page.query_selector(selector)
                    if cart_link:
                        logger.info(f"Found cart link with selector: {selector}")
                        cart_link.click()
                        self.pm.human_delay(2000, 3000)
                        page.wait_for_load_state("networkidle", timeout=10000)

                        # Verify we're actually on the cart page
                        if 'trolley' in page.url or 'basket' in page.url or 'cart' in page.url:
                            navigated = True
                            break
                        else:
                            logger.warning(f"Cart link clicked but still on: {page.url}")
                except:
                    continue

            # If clicking didn't work or didn't navigate properly, try direct navigation
            if not navigated:
                logger.info("Trying direct navigation to cart...")
                page.goto(f"{self.base_url}/webshop/trolley", wait_until="domcontentloaded")
                self.pm.human_delay(2000, 3000)
                page.wait_for_load_state("networkidle", timeout=10000)

            logger.info(f"Current URL: {page.url}")

            # Final check - make sure we're on the cart page
            if not ('trolley' in page.url or 'basket' in page.url or 'cart' in page.url):
                logger.error(f"Failed to navigate to cart page. Current URL: {page.url}")
                return {'items': [], 'subtotal': None, 'delivery_fee': None, 'total': None}

            cart_data = {
                'items': [],
                'subtotal': None,
                'delivery_fee': None,
                'total': None
            }

            # Use JavaScript to extract cart items (more reliable)
            logger.info("Extracting cart items...")
            cart_items = page.evaluate("""
                () => {
                    const items = [];
                    const seen = new Set();

                    // Strategy 1: Find quantity inputs (cart items typically have quantity controls)
                    const qtyInputs = document.querySelectorAll('input[type="number"]');
                    console.log('Found', qtyInputs.length, 'quantity inputs');

                    for (const qtyInput of qtyInputs) {
                        // Find the parent container for this cart item
                        let parent = qtyInput;
                        for (let i = 0; i < 10; i++) {
                            parent = parent.parentElement;
                            if (!parent) break;

                            // Look for product title and price within this container
                            const titleEl = parent.querySelector('h1, h2, h3, h4, h5, h6, a[href*="/products/"]');
                            const priceEls = parent.querySelectorAll('[class*="price"]');

                            if (titleEl && priceEls.length > 0) {
                                const title = titleEl.textContent.trim();

                                // Find the actual product price (not unit price)
                                let priceText = '';
                                for (const priceEl of priceEls) {
                                    const text = priceEl.textContent.trim();
                                    if (text.includes('£') && text.length < 20) {
                                        priceText = text;
                                        break;
                                    }
                                }

                                // Validate
                                if (title.length > 5 && title.length < 200 && priceText.includes('£')) {
                                    // Avoid duplicates
                                    if (seen.has(title)) break;
                                    seen.add(title);

                                    const qty = qtyInput.value || '1';
                                    const priceMatch = priceText.match(/£([0-9.]+)/);
                                    const price = priceMatch ? priceMatch[0] : priceText.trim();

                                    items.push({
                                        name: title,
                                        price: price,
                                        quantity: qty
                                    });
                                    break;
                                }
                            }
                        }
                    }

                    // Strategy 2 (fallback): If no items found, try finding cart item containers directly
                    if (items.length === 0) {
                        console.log('No items found via qty inputs, trying alternative method...');

                        // Look for elements that likely represent cart items
                        const cartItemSelectors = [
                            '[class*="trolley-item"]',
                            '[class*="cart-item"]',
                            '[class*="basket-item"]',
                            '[data-test*="item"]'
                        ];

                        for (const selector of cartItemSelectors) {
                            const elements = document.querySelectorAll(selector);
                            if (elements.length === 0) continue;

                            console.log('Found', elements.length, 'elements with selector:', selector);

                            for (const el of elements) {
                                const titleEl = el.querySelector('h1, h2, h3, h4, a[href*="/products/"]');
                                const priceEls = el.querySelectorAll('[class*="price"]');
                                const qtyInput = el.querySelector('input[type="number"]');

                                if (titleEl && priceEls.length > 0) {
                                    const title = titleEl.textContent.trim();

                                    let priceText = '';
                                    for (const priceEl of priceEls) {
                                        const text = priceEl.textContent.trim();
                                        if (text.includes('£') && text.length < 20) {
                                            priceText = text;
                                            break;
                                        }
                                    }

                                    if (title.length > 5 && title.length < 200 && priceText) {
                                        if (seen.has(title)) continue;
                                        seen.add(title);

                                        const qty = qtyInput ? qtyInput.value : '1';
                                        const priceMatch = priceText.match(/£([0-9.]+)/);
                                        const price = priceMatch ? priceMatch[0] : priceText.trim();

                                        items.push({
                                            name: title,
                                            price: price,
                                            quantity: qty
                                        });
                                    }
                                }
                            }

                            if (items.length > 0) break;
                        }
                    }

                    console.log('Final extracted items:', items.length);
                    return items;
                }
            """)

            cart_data['items'] = cart_items
            logger.info(f"Found {len(cart_items)} items in cart")

            # Extract totals using JavaScript
            try:
                totals = page.evaluate("""
                    () => {
                        const result = {subtotal: null, total: null};

                        // Look for total/subtotal text
                        const allText = document.body.innerText;
                        const lines = allText.split('\\n');

                        for (let i = 0; i < lines.length; i++) {
                            const line = lines[i].toLowerCase();
                            if (line.includes('subtotal') && i + 1 < lines.length) {
                                const nextLine = lines[i + 1];
                                if (nextLine.includes('£')) {
                                    result.subtotal = nextLine.trim();
                                }
                            }
                            if (line.includes('total') && !line.includes('subtotal') && i + 1 < lines.length) {
                                const nextLine = lines[i + 1];
                                if (nextLine.includes('£')) {
                                    result.total = nextLine.trim();
                                }
                            }
                        }
                        return result;
                    }
                """)

                if totals:
                    cart_data['subtotal'] = totals.get('subtotal')
                    cart_data['total'] = totals.get('total')
            except Exception as e:
                logger.warning(f"Could not extract totals: {e}")

            return cart_data

        except Exception as e:
            logger.error(f"Error viewing cart: {e}")
            return {'items': [], 'subtotal': None, 'delivery_fee': None, 'total': None}

    def get_delivery_slots(self, page: Page) -> List[Dict]:
        """
        Navigate to checkout and get available delivery slots.

        Args:
            page: Playwright page object

        Returns:
            List of available delivery slots with date, time, price
        """
        logger.info("Getting delivery slots")

        try:
            # Check if we're already in cart/checkout, if not navigate
            current_url = page.url
            if 'trolley' not in current_url and 'checkout' not in current_url:
                logger.info("Not in cart, clicking cart icon first...")
                try:
                    cart_icon = page.query_selector('a[href*="trolley"]')
                    if cart_icon:
                        cart_icon.click()
                        self.pm.human_delay(2000, 3000)
                        page.wait_for_load_state("networkidle", timeout=10000)
                except:
                    pass

            # Now try to find "Book slot" or "Checkout" button
            logger.info("Looking for checkout/book slot button...")
            checkout_buttons = [
                'button:has-text("Book a slot")',
                'button:has-text("book slot")',
                'a:has-text("Book a slot")',
                'a:has-text("book slot")',
                'button:has-text("Checkout")',
                'a:has-text("Checkout")',
                'a[href*="slot"]',
                'button[class*="slot"]'
            ]

            for selector in checkout_buttons:
                try:
                    btn = page.wait_for_selector(selector, timeout=3000)
                    if btn:
                        logger.info(f"Found checkout button: {selector}")
                        btn.click()
                        self.pm.human_delay(3000, 4000)
                        page.wait_for_load_state("networkidle", timeout=10000)
                        break
                except:
                    continue

            logger.info(f"Current URL: {page.url}")

            # Use JavaScript to extract delivery slots from the page
            logger.info("Extracting delivery slot information...")
            slots = page.evaluate("""
                () => {
                    const slots = [];
                    const seen = new Set();

                    // Look for clickable elements that might be slots (buttons, divs with click handlers)
                    const clickableElements = document.querySelectorAll('button, div[role="button"], [class*="slot"]');

                    for (const el of clickableElements) {
                        const text = el.textContent || '';

                        // Look for time patterns (e.g., "1pm-2pm", "13:00-14:00", "Mon 10 Jan")
                        const hasTime = /\\d{1,2}(:|am|pm|AM|PM)/i.test(text);
                        const hasDate = /(mon|tue|wed|thu|fri|sat|sun|\\d{1,2}\\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec))/i.test(text);
                        const hasPrice = /£[0-9.]+/.test(text);

                        if ((hasTime || hasDate) && text.length < 200) {
                            const slotText = text.trim();
                            if (seen.has(slotText)) continue;
                            seen.add(slotText);

                            // Try to parse out components
                            const priceMatch = text.match(/£([0-9.]+)/);
                            const timeMatch = text.match(/\\d{1,2}(:\\d{2})?(am|pm|AM|PM)?\\s*-\\s*\\d{1,2}(:\\d{2})?(am|pm|AM|PM)?/i);

                            slots.push({
                                date: hasDate ? text.split('\\n')[0] : 'Check page',
                                time: timeMatch ? timeMatch[0] : (hasTime ? 'See page' : 'N/A'),
                                price: priceMatch ? `£${priceMatch[1]}` : (hasPrice ? 'See page' : 'N/A'),
                                fullText: slotText.substring(0, 100)
                            });
                        }

                        if (slots.length >= 10) break; // Limit results
                    }

                    return slots;
                }
            """)

            logger.info(f"Found {len(slots)} potential delivery slots")
            return slots

        except Exception as e:
            logger.error(f"Error getting delivery slots: {e}")
            return []

    def select_delivery_slot(self, page: Page, slot_index: int = 0) -> bool:
        """
        Select a delivery slot (default: first available).

        Args:
            page: Playwright page object
            slot_index: Index of slot to select (0 = first/nearest available)

        Returns:
            True if slot selected successfully
        """
        logger.info(f"Selecting delivery slot {slot_index}")

        try:
            # Find slot elements
            slot_selectors = [
                '[data-test="delivery-slot"]',
                '.delivery-slot',
                '.slot-option'
            ]

            slot_elements = []
            for selector in slot_selectors:
                slot_elements = page.query_selector_all(selector)
                if slot_elements and len(slot_elements) > slot_index:
                    break

            if not slot_elements or len(slot_elements) <= slot_index:
                logger.error(f"Could not find slot at index {slot_index}")
                return False

            # Click the slot
            slot_elements[slot_index].click()
            self.pm.human_delay(1000, 2000)

            logger.info(f"✅ Selected delivery slot {slot_index}")
            return True

        except Exception as e:
            logger.error(f"Error selecting delivery slot: {e}")
            return False

    def place_order(self, page: Page, dry_run: bool = True) -> Dict:
        """
        Complete the checkout process and place the order.

        Args:
            page: Playwright page object
            dry_run: If True, stop before final confirmation (default: True for safety)

        Returns:
            Dictionary with order status and details
        """
        logger.info(f"Placing order (dry_run={dry_run})")

        result = {
            'success': False,
            'order_id': None,
            'message': '',
            'dry_run': dry_run
        }

        try:
            # Navigate through checkout steps
            # This is a simplified version - actual Ocado checkout has multiple steps

            # Find the "Place order" or "Continue" button
            checkout_button_selectors = [
                'button[data-test="place-order"]',
                'button:has-text("Place order")',
                'button:has-text("Confirm order")',
                'button.checkout-button'
            ]

            if dry_run:
                logger.info("DRY RUN: Would place order now, but stopping for safety")
                result['success'] = True
                result['message'] = "Dry run complete - order NOT placed (safety check)"
                return result

            # If not dry run, actually place the order
            for selector in checkout_button_selectors:
                try:
                    place_order_btn = page.wait_for_selector(selector, timeout=5000)
                    if place_order_btn:
                        logger.warning("⚠️  PLACING REAL ORDER!")
                        place_order_btn.click()
                        self.pm.human_delay(3000, 5000)

                        # Wait for confirmation page
                        page.wait_for_load_state("networkidle", timeout=10000)

                        # Try to extract order ID
                        order_id_elem = page.query_selector('[data-test="order-id"], .order-number, .confirmation-number')
                        if order_id_elem:
                            result['order_id'] = order_id_elem.inner_text().strip()

                        result['success'] = True
                        result['message'] = f"Order placed successfully! Order ID: {result['order_id']}"
                        logger.info(f"✅ {result['message']}")
                        return result
                except:
                    continue

            result['message'] = "Could not find place order button"
            logger.error(result['message'])
            return result

        except Exception as e:
            result['message'] = f"Error placing order: {e}"
            logger.error(result['message'])
            return result

    def clear_cart(self, page: Page) -> bool:
        """
        Clear all items from the cart.

        Args:
            page: Playwright page object

        Returns:
            True if cart cleared successfully
        """
        logger.info("Clearing cart")

        try:
            # Navigate to trolley
            page.goto(f"{self.base_url}/trolley", wait_until="domcontentloaded")
            self.pm.human_delay(2000, 3000)

            # Look for "clear trolley" or "empty basket" button
            clear_button_selectors = [
                'button:has-text("Clear trolley")',
                'button:has-text("Empty basket")',
                '[data-test="clear-trolley"]'
            ]

            for selector in clear_button_selectors:
                try:
                    clear_btn = page.wait_for_selector(selector, timeout=5000)
                    if clear_btn:
                        clear_btn.click()
                        self.pm.human_delay(1000, 2000)

                        # Confirm if there's a confirmation dialog
                        confirm_selectors = [
                            'button:has-text("Confirm")',
                            'button:has-text("Yes")',
                            'button:has-text("OK")'
                        ]
                        for confirm_selector in confirm_selectors:
                            try:
                                confirm_btn = page.wait_for_selector(confirm_selector, timeout=2000)
                                if confirm_btn:
                                    confirm_btn.click()
                                    self.pm.human_delay(1000, 2000)
                                    break
                            except:
                                continue

                        logger.info("✅ Cart cleared")
                        return True
                except:
                    continue

            logger.warning("Could not find clear cart button")
            return False

        except Exception as e:
            logger.error(f"Error clearing cart: {e}")
            return False
