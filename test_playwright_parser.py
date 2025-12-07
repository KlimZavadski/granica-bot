"""
Quick test of Playwright parser.
"""

import asyncio
import logging
from datetime import date, timedelta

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


async def test_playwright():
    """Test Playwright parser."""

    logger.info("="*60)
    logger.info("Testing Playwright Parser")
    logger.info("="*60)

    db = get_db()
    parser = BusforParser()
    agent = ScheduleFetchAgent(db, parsers=[parser])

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

        # Show samples
        if result.data:
            logger.info("\nSample schedules:")
            for i, sample in enumerate(result.data[:3]):
                logger.info(f"\n  {i+1}. {sample['origin']} → {sample['destination']}")
                logger.info(f"     Departure UTC: {sample['departure_time_utc']}")
                logger.info(f"     Carrier: {sample.get('carrier_id', 'N/A')}")
                logger.info(f"     Price: {sample['price']} {sample['currency']}")
                logger.info(f"     Source: {sample['source']}")

    except Exception as e:
        logger.error(f"✗ Test failed: {e}", exc_info=True)


if __name__ == "__main__":
    asyncio.run(test_playwright())

