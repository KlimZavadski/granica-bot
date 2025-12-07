"""
Base class for bus schedule parsers.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional


@dataclass
class Schedule:
    """Normalized schedule entry."""

    # Route
    origin: str
    destination: str

    # Timing (UTC)
    departure_time_utc: datetime
    arrival_time_utc: Optional[datetime] = None

    # Carrier
    carrier_name: str = "Unknown"

    # Pricing
    price: Optional[Decimal] = None
    currency: str = "BYN"

    # External reference
    external_id: Optional[str] = None
    source: str = "unknown"

    # Metadata
    active: bool = True

    def __post_init__(self):
        """Validate and normalize data."""
        # Normalize city names
        self.origin = self._normalize_city(self.origin)
        self.destination = self._normalize_city(self.destination)

        # Validate times
        if self.arrival_time_utc and self.arrival_time_utc < self.departure_time_utc:
            raise ValueError(
                f"Arrival time {self.arrival_time_utc} cannot be before "
                f"departure time {self.departure_time_utc}"
            )

    @staticmethod
    def _normalize_city(city: str) -> str:
        """Normalize city name."""
        # Map common variations to canonical names
        city_map = {
            "минск": "Минск",
            "minsk": "Минск",
            "варшава": "Варшава",
            "warsaw": "Варшава",
            "warszawa": "Варшава",
            "вильнюс": "Вильнюс",
            "vilnius": "Вильнюс",
            "брест": "Брест",
            "brest": "Брест",
        }

        city_lower = city.strip().lower()
        return city_map.get(city_lower, city.strip().title())


class BaseBusScheduleParser(ABC):
    """Base class for bus schedule parsers."""

    def __init__(self):
        """Initialize parser."""
        self.source_name = "unknown"

    @abstractmethod
    async def fetch_schedules(
        self,
        origin: str,
        destination: str,
        date_from: date,
        date_to: Optional[date] = None
    ) -> List[Schedule]:
        """
        Fetch schedules for a given route and date range.

        Args:
            origin: Departure city
            destination: Arrival city
            date_from: Start date
            date_to: End date (defaults to date_from)

        Returns:
            List of Schedule objects

        Raises:
            ValueError: Invalid input parameters
            RuntimeError: Fetching failed
        """
        pass

    @abstractmethod
    def normalize_carrier_name(self, raw_name: str) -> str:
        """
        Normalize carrier name from raw scraped data.

        Args:
            raw_name: Raw carrier name from source

        Returns:
            Normalized carrier name matching database
        """
        pass

    def validate_schedule(self, schedule: Schedule) -> bool:
        """
        Validate a schedule entry.

        Args:
            schedule: Schedule to validate

        Returns:
            True if valid, False otherwise
        """
        # Check required fields
        if not schedule.origin or not schedule.destination:
            return False

        if not schedule.departure_time_utc:
            return False

        # Check departure is not too far in past (allow 1 hour buffer)
        now = datetime.utcnow()
        if schedule.departure_time_utc < now.replace(hour=now.hour - 1, minute=0, second=0):
            return False

        # Check carrier name
        if not schedule.carrier_name or schedule.carrier_name == "Unknown":
            return False

        return True
