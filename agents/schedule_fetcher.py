"""
Schedule Fetch Agent - Iteration 2.

Periodically fetches bus schedules from various sources (busfor.by, etc.)
and stores them in the database.

See AGENTS.md section 3.1 for full specification.
"""

import logging
from datetime import date, timedelta
from typing import List, Optional
from uuid import UUID

from supabase import Client

from .parsers import BaseBusScheduleParser, Schedule
from .parsers.busfor import BusforParser
from .parsers.busfor_http import BusforHttpParser
from .utils import retry_on_failure, validate_route

logger = logging.getLogger(__name__)


class ScheduleFetchAgent:
    """
    Schedule Fetch Agent.

    Responsibilities:
    - Fetch schedules from various sources
    - Normalize to unified structure
    - Deduplicate using external_id
    - Save to database
    - Log errors and retries

    Principles:
    - Deterministic: same input → same output
    - Idempotent: can be safely re-run
    - Graceful failure: never crash the system
    """

    def __init__(
        self,
        db: Client,
        parsers: Optional[List[BaseBusScheduleParser]] = None
    ):
        """
        Initialize agent.

        Args:
            db: Supabase client
            parsers: List of parsers (defaults to [BusforHttpParser] - HTTP fallback)
        """
        self.db = db
        # Use HTTP parser by default (Playwright crashes on macOS)
        self.parsers = parsers or [BusforHttpParser()]

        # Cache carrier IDs
        self._carrier_cache = {}

    async def fetch_and_store(
        self,
        origin: str,
        destination: str,
        date_from: date,
        date_to: Optional[date] = None,
        source: str = "busfor"
    ) -> int:
        """
        Fetch schedules and store in database.

        Args:
            origin: Departure city
            destination: Arrival city
            date_from: Start date
            date_to: End date (optional)
            source: Parser source name

        Returns:
            Number of schedules saved

        Raises:
            ValueError: Invalid parameters
            RuntimeError: Fetching failed after retries
        """
        # Validate
        validate_route(origin, destination)

        if date_to is None:
            date_to = date_from

        if date_to < date_from:
            raise ValueError("date_to must be >= date_from")

        # Find parser
        parser = self._get_parser(source)
        if not parser:
            raise ValueError(f"No parser found for source: {source}")

        logger.info(
            f"Fetching schedules: {origin} → {destination}, "
            f"{date_from} to {date_to}, source={source}"
        )

        # Fetch schedules
        schedules = await self._fetch_with_retry(
            parser, origin, destination, date_from, date_to
        )

        logger.info(f"Fetched {len(schedules)} schedules from {source}")

        # Filter valid schedules
        valid_schedules = [s for s in schedules if parser.validate_schedule(s)]

        if len(valid_schedules) < len(schedules):
            logger.warning(
                f"Filtered out {len(schedules) - len(valid_schedules)} "
                f"invalid schedules"
            )

        # Save to database
        saved_count = await self._save_schedules(valid_schedules)

        logger.info(f"Saved {saved_count} schedules to database")

        return saved_count

    def _get_parser(self, source: str) -> Optional[BaseBusScheduleParser]:
        """Get parser by source name."""
        for parser in self.parsers:
            if parser.source_name == source:
                return parser
        return None

    @retry_on_failure(max_attempts=3)
    async def _fetch_with_retry(
        self,
        parser: BaseBusScheduleParser,
        origin: str,
        destination: str,
        date_from: date,
        date_to: date
    ) -> List[Schedule]:
        """Fetch schedules with retry logic."""
        return await parser.fetch_schedules(origin, destination, date_from, date_to)

    async def _save_schedules(self, schedules: List[Schedule]) -> int:
        """
        Save schedules to database with deduplication.

        Args:
            schedules: List of schedules

        Returns:
            Number of schedules saved/updated
        """
        saved_count = 0

        for schedule in schedules:
            try:
                # Get carrier_id
                carrier_id = await self._get_carrier_id(schedule.carrier_name)

                # Prepare data
                data = {
                    "carrier_id": str(carrier_id) if carrier_id else None,
                    "origin": schedule.origin,
                    "destination": schedule.destination,
                    "departure_time_utc": schedule.departure_time_utc.isoformat(),
                    "arrival_time_utc": (
                        schedule.arrival_time_utc.isoformat()
                        if schedule.arrival_time_utc else None
                    ),
                    "price": float(schedule.price) if schedule.price else None,
                    "currency": schedule.currency,
                    "external_id": schedule.external_id,
                    "source": schedule.source,
                    "active": schedule.active,
                }

                # Upsert (insert or update on conflict)
                result = self.db.table("schedules").upsert(
                    data,
                    on_conflict="carrier_id,external_id,departure_time_utc,source"
                ).execute()

                if result.data:
                    saved_count += 1

            except Exception as e:
                logger.error(
                    f"Failed to save schedule {schedule.external_id}: {e}",
                    exc_info=True
                )

        return saved_count

    async def _get_carrier_id(self, carrier_name: str) -> Optional[UUID]:
        """
        Get carrier ID from name, with caching.

        Args:
            carrier_name: Carrier name

        Returns:
            Carrier UUID or None
        """
        # Check cache
        if carrier_name in self._carrier_cache:
            return self._carrier_cache[carrier_name]

        # Query database
        result = self.db.table("carriers").select("id").eq("name", carrier_name).execute()

        if result.data and len(result.data) > 0:
            carrier_id = UUID(result.data[0]["id"])
            self._carrier_cache[carrier_name] = carrier_id
            return carrier_id

        logger.warning(f"Carrier not found in database: {carrier_name}")
        return None

    async def fetch_popular_routes(
        self,
        date_from: Optional[date] = None,
        days_ahead: int = 7
    ) -> int:
        """
        Fetch schedules for popular routes.

        Args:
            date_from: Start date (defaults to today)
            days_ahead: Number of days to fetch

        Returns:
            Total number of schedules saved
        """
        if date_from is None:
            date_from = date.today()

        date_to = date_from + timedelta(days=days_ahead)

        # Popular routes
        routes = [
            ("Минск", "Варшава"),
            ("Варшава", "Минск"),
            ("Минск", "Вильнюс"),
            ("Вильнюс", "Минск"),
        ]

        total_saved = 0

        for origin, destination in routes:
            try:
                count = await self.fetch_and_store(
                    origin, destination, date_from, date_to, source="busfor"
                )
                total_saved += count
            except Exception as e:
                logger.error(
                    f"Failed to fetch {origin} → {destination}: {e}",
                    exc_info=True
                )

        return total_saved
