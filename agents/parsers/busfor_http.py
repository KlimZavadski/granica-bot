"""
Busfor.by schedule parser using direct HTTP requests (no browser).

This is a fallback approach when Playwright crashes on macOS.
Uses httpx with proper headers to bypass basic bot detection.
"""

import logging
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import List, Optional
import re

import pytz

try:
    import httpx
    from bs4 import BeautifulSoup
    HTTPX_AVAILABLE = True
except ImportError:
    HTTPX_AVAILABLE = False
    httpx = None
    BeautifulSoup = None

from .base import BaseBusScheduleParser, Schedule

logger = logging.getLogger(__name__)


class BusforHttpParser(BaseBusScheduleParser):
    """Parser for busfor.by using HTTP requests (no browser)."""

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

    def __init__(self):
        """Initialize busfor HTTP parser."""
        super().__init__()
        self.source_name = "busfor"
        self.base_url = "https://busfor.by"

        # Headers to mimic real browser
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Cache-Control": "max-age=0",
        }

    async def fetch_schedules(
        self,
        origin: str,
        destination: str,
        date_from: date,
        date_to: Optional[date] = None
    ) -> List[Schedule]:
        """
        Fetch schedules from busfor.by using HTTP requests.

        Args:
            origin: Departure city (e.g. "Минск")
            destination: Arrival city (e.g. "Варшава")
            date_from: Start date
            date_to: End date (optional, defaults to date_from)

        Returns:
            List of Schedule objects
        """
        if not HTTPX_AVAILABLE:
            logger.error("httpx and beautifulsoup4 not installed. Install with: pip install httpx beautifulsoup4")
            return []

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
                    origin, destination, origin_id, destination_id, current_date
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
        search_date: date
    ) -> List[Schedule]:
        """Fetch schedules for a specific date using HTTP."""

        # Build URL
        url = (
            f"{self.base_url}/автобусы/{origin}/{destination}"
            f"?from_id={origin_id}&to_id={destination_id}"
            f"&on={search_date.isoformat()}&passengers=1"
        )

        logger.info(f"Fetching from: {url}")

        async with httpx.AsyncClient(headers=self.headers, timeout=30.0, follow_redirects=True) as client:
            try:
                response = await client.get(url)
                response.raise_for_status()

                # Parse HTML
                soup = BeautifulSoup(response.text, 'html.parser')

                # Extract schedules
                schedules = self._extract_schedules_from_html(soup, origin, destination, search_date)

                logger.info(f"Extracted {len(schedules)} schedules from HTML")

                return schedules

            except httpx.HTTPStatusError as e:
                logger.error(f"HTTP error {e.response.status_code}: {e}")
                return []
            except Exception as e:
                logger.error(f"Error fetching: {e}", exc_info=True)
                return []

    def _extract_schedules_from_html(
        self,
        soup: BeautifulSoup,
        origin: str,
        destination: str,
        search_date: date
    ) -> List[Schedule]:
        """Extract schedule data from HTML."""

        schedules = []

        # Try multiple selectors for trip cards
        # busfor.by uses dynamic class names
        trip_cards = (
            soup.find_all('div', class_=re.compile(r'trip.*preview', re.I)) or
            soup.find_all('div', class_=re.compile(r'Trip.*Preview', re.I)) or
            soup.find_all('article') or
            soup.find_all('div', {'data-testid': re.compile(r'trip', re.I)})
        )

        logger.info(f"Found {len(trip_cards)} potential trip cards")

        for card in trip_cards:
            try:
                # Extract times
                time_elements = card.find_all(string=re.compile(r'\d{2}:\d{2}'))
                if len(time_elements) < 1:
                    continue

                departure_text = time_elements[0].strip() if time_elements else None
                arrival_text = time_elements[-1].strip() if len(time_elements) > 1 else None

                if not departure_text:
                    continue

                # Extract carrier
                carrier_text = "Busfor"
                carrier_elem = (
                    card.find(string=re.compile(r'(FlixBus|Ecolines|Lux)', re.I)) or
                    card.find('img', alt=re.compile(r'.*', re.I))
                )
                if carrier_elem:
                    if hasattr(carrier_elem, 'strip'):
                        carrier_text = carrier_elem.strip()
                    elif carrier_elem.get('alt'):
                        carrier_text = carrier_elem['alt']

                # Extract price
                price_value = None
                price_elem = card.find(string=re.compile(r'\d+[.,]\d+.*руб', re.I))
                if price_elem:
                    price_value = self._parse_price(str(price_elem))

                # Parse times to UTC
                try:
                    departure_utc = self._parse_time_to_utc(
                        departure_text, search_date, origin
                    )
                except Exception as e:
                    logger.warning(f"Failed to parse departure time '{departure_text}': {e}")
                    continue

                arrival_utc = None
                if arrival_text and arrival_text != departure_text:
                    try:
                        arrival_utc = self._parse_time_to_utc(
                            arrival_text, search_date, destination
                        )
                        # If arrival < departure, it's next day
                        if arrival_utc < departure_utc:
                            arrival_utc = arrival_utc + timedelta(days=1)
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
                    external_id=None,
                    source="busfor",
                    active=True
                )

                schedules.append(schedule)
                logger.debug(
                    f"Parsed: {departure_text} - {carrier_normalized} - "
                    f"{price_value} BYN"
                )

            except Exception as e:
                logger.warning(f"Failed to parse trip card: {e}")
                continue

        return schedules

    def normalize_carrier_name(self, raw_name: str) -> str:
        """Normalize carrier name from busfor.by."""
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
        """Convert local time string to UTC datetime."""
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
        """Parse price string to Decimal."""
        try:
            # Extract numbers
            match = re.search(r'(\d+[.,]\d+)', price_str)
            if match:
                clean = match.group(1).replace(",", ".")
                return Decimal(clean)
        except Exception as e:
            logger.warning(f"Failed to parse price '{price_str}': {e}")
        return None


