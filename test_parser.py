"""
Test script for schedule parser infrastructure.

Usage:
    python test_parser.py
"""

import asyncio
import logging
from datetime import date

from config import settings
from database.db import get_db
from agents.schedule_fetcher import ScheduleFetchAgent
from agents.parsers.busfor import BusforParser

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


async def test_parser_infrastructure():
    """Test parser infrastructure without actual scraping."""

    logger.info("=== Testing Schedule Parser Infrastructure ===")

    # Initialize database
    logger.info("1. Initializing database connection...")
    db = get_db()
    logger.info("✓ Database connected")

    # Initialize parser
    logger.info("2. Initializing Busfor parser...")
    parser = BusforParser()
    logger.info(f"✓ Parser initialized: {parser.source_name}")

    # Test city ID mapping
    logger.info("3. Testing city ID mapping...")
    test_cities = ["Минск", "Варшава", "Вильнюс"]
    for city in test_cities:
        city_id = parser.CITY_IDS.get(city)
        timezone = parser.TIMEZONES.get(city)
        logger.info(f"  {city}: ID={city_id}, TZ={timezone}")

    # Test carrier name normalization
    logger.info("4. Testing carrier name normalization...")
    test_carriers = ["FlixBus", "flix bus", "ECOLINES", "Lux Express"]
    for carrier in test_carriers:
        normalized = parser.normalize_carrier_name(carrier)
        logger.info(f"  '{carrier}' → '{normalized}'")

    # Initialize agent
    logger.info("5. Initializing Schedule Fetch Agent...")
    agent = ScheduleFetchAgent(db, parsers=[parser])
    logger.info(f"✓ Agent initialized with {len(agent.parsers)} parser(s)")

    # Test carrier cache
    logger.info("6. Testing carrier lookup...")
    carrier_id = await agent._get_carrier_id("FlixBus")
    if carrier_id:
        logger.info(f"✓ Found carrier: FlixBus (ID: {carrier_id})")
    else:
        logger.warning("⚠ Carrier not found in database")

    logger.info("\n=== Infrastructure Test Complete ===")
    logger.info("Next steps:")
    logger.info("1. Run migration: scripts/run_migration.sh database/migrations/005_create_schedules_table.sql")
    logger.info("2. Install Playwright: pip install playwright && playwright install chromium")
    logger.info("3. Implement Playwright scraping in agents/parsers/busfor.py")


async def test_fetch_simulation():
    """Simulate fetch without actual scraping."""

    logger.info("\n=== Testing Fetch Flow (Simulation) ===")

    db = get_db()
    agent = ScheduleFetchAgent(db)

    try:
        # This will attempt to fetch but return empty list (not implemented yet)
        count = await agent.fetch_and_store(
            origin="Минск",
            destination="Варшава",
            date_from=date.today(),
            source="busfor"
        )
        logger.info(f"Fetch completed: {count} schedules saved")
    except Exception as e:
        logger.error(f"Fetch failed (expected): {e}")


if __name__ == "__main__":
    asyncio.run(test_parser_infrastructure())
    asyncio.run(test_fetch_simulation())
