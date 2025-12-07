"""
Busfor.by schedule parser using Playwright.
"""

import logging
import os
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import List, Optional

import pytz

# Playwright is optional - install with: pip install playwright && playwright install chromium
try:
    from playwright.async_api import async_playwright, Page, TimeoutError as PlaywrightTimeout
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    async_playwright = None
    Page = None
    PlaywrightTimeout = Exception

from .base import BaseBusScheduleParser, Schedule

logger = logging.getLogger(__name__)


class BusforParser(BaseBusScheduleParser):
    """Parser for busfor.by."""

    # City IDs from busfor.by
    CITY_IDS = {
        "Минск": "4102",
        "Варшава": "3465",
        "Вильнюс": "4105",
        "Брест": "4089",
    }

    # Timezone mapping
    TIMEZONES = {
        "Минск": "Europe/Minsk",
        "Варшава": "Europe/Warsaw",
        "Вильнюс": "Europe/Vilnius",
        "Брест": "Europe/Minsk",
    }

    def __init__(self, proxy: str = None):
        """
        Initialize busfor parser.

        Args:
            proxy: Optional proxy URL (e.g. "http://user:pass@host:port")
                   Can also be set via BUSFOR_PROXY env var
        """
        super().__init__()
        self.source_name = "busfor"
        self.base_url = "https://busfor.by"
        self.proxy = proxy or os.getenv("BUSFOR_PROXY")

    async def fetch_schedules(
        self,
        origin: str,
        destination: str,
        date_from: date,
        date_to: Optional[date] = None
    ) -> List[Schedule]:
        """
        Fetch schedules from busfor.by.

        Args:
            origin: Departure city (e.g. "Минск")
            destination: Arrival city (e.g. "Варшава")
            date_from: Start date
            date_to: End date (optional, defaults to date_from)

        Returns:
            List of Schedule objects
        """
        if date_to is None:
            date_to = date_from

        # Normalize city names
        origin = Schedule._normalize_city(origin)
        destination = Schedule._normalize_city(destination)

        # Get city IDs
        origin_id = self.CITY_IDS.get(origin)
        destination_id = self.CITY_IDS.get(destination)

        if not origin_id or not destination_id:
            raise ValueError(
                f"Unsupported route: {origin} → {destination}. "
                f"Supported cities: {list(self.CITY_IDS.keys())}"
            )

        schedules = []

        # Fetch for each date in range
        current_date = date_from
        while current_date <= date_to:
            try:
                daily_schedules = await self._fetch_for_date(
                    origin, destination, origin_id, destination_id, current_date, self.proxy
                )
                schedules.extend(daily_schedules)
                logger.info(
                    f"Fetched {len(daily_schedules)} schedules for "
                    f"{origin} → {destination} on {current_date}"
                )
            except Exception as e:
                logger.error(
                    f"Failed to fetch schedules for {current_date}: {e}",
                    exc_info=True
                )

            current_date += timedelta(days=1)

        return schedules

    async def _fetch_for_date(
        self,
        origin: str,
        destination: str,
        origin_id: str,
        destination_id: str,
        search_date: date,
        proxy: str = None
    ) -> List[Schedule]:
        """
        Fetch schedules for a specific date using Playwright.

        Args:
            proxy: Optional proxy URL (e.g. "http://user:pass@host:port")
        """

        if not PLAYWRIGHT_AVAILABLE:
            logger.warning(
                "Playwright not installed. Install with: "
                "pip install playwright && playwright install chromium"
            )
            return []

        # Build URL
        url = (
            f"{self.base_url}/автобусы/{origin}/{destination}"
            f"?from_id={origin_id}&to_id={destination_id}"
            f"&on={search_date.isoformat()}&passengers=1"
        )

        logger.info(f"Fetching from: {url}")
        if proxy:
            logger.info(f"Using proxy: {proxy}")

        schedules = []

        async with async_playwright() as p:
            # Launch browser with anti-detection
            launch_args = [
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--no-sandbox',
            ]

            browser = await p.chromium.launch(
                headless=True,
                args=launch_args,
                proxy={'server': proxy} if proxy else None
            )

            context_args = {
                'viewport': {'width': 1920, 'height': 1080},
                'user_agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'locale': 'ru-RU',
            }

            if proxy:
                context_args['proxy'] = {'server': proxy}

            context = await browser.new_context(**context_args)
            page = await context.new_page()

            # Hide webdriver flag
            await page.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
            """)

            try:
                # Navigate to search page
                await page.goto(url, timeout=30000, wait_until='networkidle')

                # Wait for results to load
                # Look for schedule items or "no results" message
                try:
                    # Wait for either results or error message
                    await page.wait_for_selector(
                        'div[class*="trip"], div[class*="Trip"]',
                        timeout=15000
                    )
                except PlaywrightTimeout:
                    logger.warning(f"No schedules found for {origin} → {destination} on {search_date}")
                    await context.close()
                    await browser.close()
                    return []

                # Click "Show more" button if it exists
                show_more_clicked = True
                while show_more_clicked:
                    try:
                        show_more_button = page.locator('button:has-text("Показать еще")')
                        if await show_more_button.count() > 0 and await show_more_button.is_visible():
                            await show_more_button.click()
                            await page.wait_for_timeout(1000)  # Wait for new items to load
                        else:
                            show_more_clicked = False
                    except Exception:
                        show_more_clicked = False

                # Extract schedule data
                schedules = await self._extract_schedules(page, origin, destination, search_date)

                logger.info(f"Extracted {len(schedules)} schedules from page")

            except Exception as e:
                logger.error(f"Error fetching schedules: {e}", exc_info=True)

            finally:
                await context.close()
                await browser.close()

        return schedules

    async def _extract_schedules(
        self,
        page: Page,
        origin: str,
        destination: str,
        search_date: date
    ) -> List[Schedule]:
        """Extract schedule data from page."""

        schedules = []

        # Find all trip cards
        # busfor.by uses dynamic class names, so we need to be flexible
        trip_cards = await page.query_selector_all('div[class*="trip"], div[class*="Trip"]')

        logger.info(f"Found {len(trip_cards)} trip cards on page")

        for card in trip_cards:
            try:
                # Extract departure time
                departure_elem = await card.query_selector('[class*="time"]:first-child, [class*="Time"]:first-child')
                if not departure_elem:
                    continue

                departure_text = await departure_elem.text_content()
                if not departure_text:
                    continue

                departure_text = departure_text.strip()

                # Extract arrival time (optional)
                arrival_text = None
                arrival_elems = await card.query_selector_all('[class*="time"], [class*="Time"]')
                if len(arrival_elems) >= 2:
                    arrival_text = await arrival_elems[-1].text_content()
                    if arrival_text:
                        arrival_text = arrival_text.strip()

                # Extract carrier name
                carrier_text = "Busfor"  # Default
                carrier_elem = await card.query_selector('[class*="carrier"], [class*="Carrier"], [class*="company"]')
                if carrier_elem:
                    carrier_raw = await carrier_elem.text_content()
                    if carrier_raw:
                        carrier_text = carrier_raw.strip()

                # Extract price
                price_value = None
                price_elem = await card.query_selector('[class*="price"], [class*="Price"]')
                if price_elem:
                    price_text = await price_elem.text_content()
                    if price_text:
                        price_value = self._parse_price(price_text)

                # Parse times to UTC
                try:
                    departure_utc = self._parse_time_to_utc(
                        departure_text, search_date, origin
                    )
                except Exception as e:
                    logger.warning(f"Failed to parse departure time '{departure_text}': {e}")
                    continue

                arrival_utc = None
                if arrival_text:
                    try:
                        # Arrival might be next day
                        arrival_utc = self._parse_time_to_utc(
                            arrival_text, search_date, destination
                        )
                        # If arrival < departure, it's next day
                        if arrival_utc < departure_utc:
                            arrival_utc = arrival_utc.replace(
                                day=arrival_utc.day + 1
                            )
                    except Exception as e:
                        logger.warning(f"Failed to parse arrival time '{arrival_text}': {e}")

                # Normalize carrier name
                carrier_normalized = self.normalize_carrier_name(carrier_text)

                # Create Schedule object
                schedule = Schedule(
                    origin=origin,
                    destination=destination,
                    departure_time_utc=departure_utc,
                    arrival_time_utc=arrival_utc,
                    carrier_name=carrier_normalized,
                    price=price_value,
                    currency="BYN",
                    external_id=None,  # busfor doesn't expose trip ID easily
                    source="busfor",
                    active=True
                )

                schedules.append(schedule)
                logger.debug(
                    f"Parsed: {departure_text} ({departure_utc.isoformat()}) "
                    f"- {carrier_normalized} - {price_value} BYN"
                )

            except Exception as e:
                logger.warning(f"Failed to parse trip card: {e}")
                continue

        return schedules

    def normalize_carrier_name(self, raw_name: str) -> str:
        """
        Normalize carrier name from busfor.by.

        Args:
            raw_name: Raw carrier name

        Returns:
            Normalized name
        """
        # Mapping of common variations
        carrier_map = {
            "flixbus": "FlixBus",
            "flix bus": "FlixBus",
            "ecolines": "Ecolines",
            "eco lines": "Ecolines",
            "lux express": "Lux Express",
            "luxexpress": "Lux Express",
            "simple express": "Simple Express",
            "simpleexpress": "Simple Express",
            "busfor": "Busfor",
        }

        normalized = raw_name.strip().lower()
        return carrier_map.get(normalized, raw_name.strip())

    def _parse_time_to_utc(
        self,
        time_str: str,
        search_date: date,
        city: str
    ) -> datetime:
        """
        Convert local time string to UTC datetime.

        Args:
            time_str: Time string like "23:30"
            search_date: Date of departure
            city: City name for timezone lookup

        Returns:
            UTC datetime
        """
        # Parse time
        hour, minute = map(int, time_str.split(":"))

        # Create naive datetime in local timezone
        tz_name = self.TIMEZONES.get(city, "Europe/Minsk")
        tz = pytz.timezone(tz_name)

        local_dt = tz.localize(
            datetime(search_date.year, search_date.month, search_date.day, hour, minute)
        )

        # Convert to UTC
        return local_dt.astimezone(pytz.UTC).replace(tzinfo=None)

    def _parse_price(self, price_str: str) -> Optional[Decimal]:
        """
        Parse price string to Decimal.

        Args:
            price_str: Price string like "150.00 руб"

        Returns:
            Decimal price or None
        """
        try:
            # Remove currency and spaces
            clean = price_str.replace("руб", "").replace("BYN", "").strip()
            return Decimal(clean)
        except Exception as e:
            logger.warning(f"Failed to parse price '{price_str}': {e}")
            return None
