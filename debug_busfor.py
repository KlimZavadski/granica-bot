"""
Debug script to investigate busfor.by page structure.
"""

import asyncio
import logging
from datetime import date, timedelta
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


async def debug_busfor():
    """Debug busfor.by page."""

    tomorrow = date.today() + timedelta(days=1)
    url = f"https://busfor.by/автобусы/Минск/Варшава?from_id=4102&to_id=3465&on={tomorrow.isoformat()}&passengers=1"

    logger.info(f"Opening: {url}")

    async with async_playwright() as p:
        # Launch browser with anti-detection settings
        logger.info("Launching browser with stealth mode...")
        browser = await p.chromium.launch(
            headless=False,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--no-sandbox',
            ]
        )

        context = await browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            locale='ru-RU',
        )

        # Apply stealth to context
        stealth_config = Stealth()
        page = await context.new_page()

        # Add extra scripts to avoid detection
        await page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)

        # Navigate
        logger.info("Navigating...")
        await page.goto(url, timeout=30000, wait_until='networkidle')

        # Wait a bit for dynamic content
        logger.info("Waiting for page to load...")
        await page.wait_for_timeout(5000)

        # Take screenshot
        screenshot_path = "busfor_debug.png"
        await page.screenshot(path=screenshot_path, full_page=True)
        logger.info(f"Screenshot saved: {screenshot_path}")

        # Save HTML
        html_content = await page.content()
        html_path = "busfor_debug.html"
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html_content)
        logger.info(f"HTML saved: {html_path}")

        # Try to find elements
        logger.info("\nLooking for trip elements...")

        # Try different selectors
        selectors = [
            'div[class*="trip"]',
            'div[class*="Trip"]',
            'article',
            '[data-testid*="trip"]',
            '.trip-card',
            '.trip',
            '[class*="schedule"]',
            '[class*="ride"]',
        ]

        for selector in selectors:
            elements = await page.query_selector_all(selector)
            if elements:
                logger.info(f"  ✓ Found {len(elements)} elements with: {selector}")
                # Get first element's HTML
                if elements:
                    first_html = await elements[0].inner_html()
                    logger.info(f"    First element preview: {first_html[:200]}...")
            else:
                logger.info(f"  ✗ No elements with: {selector}")

        # Check page title
        title = await page.title()
        logger.info(f"\nPage title: {title}")

        # Check for error messages
        error_messages = await page.query_selector_all('text=/Ничего не найдено|Рейсов не найдено|No results/i')
        if error_messages:
            logger.warning(f"Found error message on page!")

        logger.info("\nDebug complete, closing browser...")

        await browser.close()


if __name__ == "__main__":
    try:
        asyncio.run(debug_busfor())
    except KeyboardInterrupt:
        logger.info("Interrupted")

