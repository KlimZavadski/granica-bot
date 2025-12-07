"""
Test real schedule parsing from busfor.by.

This script actually fetches data from busfor.by and saves it to the database.

Usage:
    python test_real_parser.py
"""

import asyncio
import logging
from datetime import date, timedelta

from config import settings
from database.db import get_db
from agents.schedule_fetcher import ScheduleFetchAgent

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


async def test_single_route():
    """Test fetching single route."""

    logger.info("=== Test: Single Route ===")

    db = get_db()
    agent = ScheduleFetchAgent(db)

    # Fetch Минск → Варшава for tomorrow
    tomorrow = date.today() + timedelta(days=1)

    logger.info(f"Fetching: Минск → Варшава on {tomorrow}")

    try:
        count = await agent.fetch_and_store(
            origin="Минск",
            destination="Варшава",
            date_from=tomorrow,
            source="busfor"
        )

        logger.info(f"✓ Successfully saved {count} schedules")

        # Query back from database
        result = db.table("schedules").select("*").eq("origin", "Минск").eq("destination", "Варшава").execute()

        logger.info(f"✓ Database now has {len(result.data)} total schedules for this route")

        # Show sample
        if result.data:
            sample = result.data[0]
            logger.info(f"\nSample schedule:")
            logger.info(f"  Origin: {sample['origin']}")
            logger.info(f"  Destination: {sample['destination']}")
            logger.info(f"  Departure UTC: {sample['departure_time_utc']}")
            logger.info(f"  Price: {sample['price']} {sample['currency']}")
            logger.info(f"  Source: {sample['source']}")

    except Exception as e:
        logger.error(f"✗ Test failed: {e}", exc_info=True)


async def test_date_range():
    """Test fetching multiple dates."""

    logger.info("\n=== Test: Date Range ===")

    db = get_db()
    agent = ScheduleFetchAgent(db)

    # Fetch next 3 days
    date_from = date.today() + timedelta(days=1)
    date_to = date_from + timedelta(days=2)

    logger.info(f"Fetching: Минск → Варшава from {date_from} to {date_to}")

    try:
        count = await agent.fetch_and_store(
            origin="Минск",
            destination="Варшава",
            date_from=date_from,
            date_to=date_to,
            source="busfor"
        )

        logger.info(f"✓ Successfully saved {count} schedules across {(date_to - date_from).days + 1} days")

    except Exception as e:
        logger.error(f"✗ Test failed: {e}", exc_info=True)


async def test_reverse_route():
    """Test fetching reverse route."""

    logger.info("\n=== Test: Reverse Route ===")

    db = get_db()
    agent = ScheduleFetchAgent(db)

    tomorrow = date.today() + timedelta(days=1)

    logger.info(f"Fetching: Варшава → Минск on {tomorrow}")

    try:
        count = await agent.fetch_and_store(
            origin="Варшава",
            destination="Минск",
            date_from=tomorrow,
            source="busfor"
        )

        logger.info(f"✓ Successfully saved {count} schedules")

    except Exception as e:
        logger.error(f"✗ Test failed: {e}", exc_info=True)


async def test_popular_routes():
    """Test fetching all popular routes."""

    logger.info("\n=== Test: Popular Routes ===")

    db = get_db()
    agent = ScheduleFetchAgent(db)

    logger.info("Fetching popular routes for next 3 days...")

    try:
        total = await agent.fetch_popular_routes(
            date_from=date.today() + timedelta(days=1),
            days_ahead=3
        )

        logger.info(f"✓ Successfully saved {total} total schedules")

        # Show statistics
        result = db.table("schedules").select("origin, destination").execute()

        routes = {}
        for schedule in result.data:
            key = f"{schedule['origin']} → {schedule['destination']}"
            routes[key] = routes.get(key, 0) + 1

        logger.info("\nSchedules by route:")
        for route, count in sorted(routes.items()):
            logger.info(f"  {route}: {count}")

    except Exception as e:
        logger.error(f"✗ Test failed: {e}", exc_info=True)


async def main():
    """Run all tests."""

    logger.info("="*60)
    logger.info("Real Parser Test Suite")
    logger.info("="*60)

    # Run tests sequentially
    await test_single_route()
    await test_reverse_route()
    # await test_date_range()  # Uncomment to test date ranges
    # await test_popular_routes()  # Uncomment to test all routes

    logger.info("\n" + "="*60)
    logger.info("Test suite completed!")
    logger.info("="*60)


if __name__ == "__main__":
    asyncio.run(main())
