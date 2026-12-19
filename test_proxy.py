#!/usr/bin/env python3
"""
Test proxy connection and busfor parser with deployed proxy.
"""

import asyncio
import logging
import os
from datetime import date, timedelta

import httpx

from database.db import get_db
from agents.schedule_fetcher import ScheduleFetchAgent
from agents.parsers.busfor import BusforParser

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def test_proxy_connection(proxy_url: str):
    """Test if proxy is accessible."""
    logger.info("=" * 60)
    logger.info("Testing Proxy Connection")
    logger.info("=" * 60)

    try:
        logger.info(f"Testing proxy: {proxy_url}")

        async with httpx.AsyncClient(
            proxies={"http://": proxy_url, "https://": proxy_url},
            timeout=15.0,
            follow_redirects=True
        ) as client:
            # Test 1: Get IP through proxy
            logger.info("\n1. Testing IP detection...")
            response = await client.get("https://api.ipify.org")
            if response.status_code == 200:
                proxy_ip = response.text.strip()
                logger.info(f"   ✅ Proxy IP: {proxy_ip}")
            else:
                logger.error(f"   ❌ Failed: HTTP {response.status_code}")
                return False

            # Test 2: Test busfor.by access
            logger.info("\n2. Testing busfor.by access...")
            response = await client.get("https://busfor.by", timeout=15.0)

            if response.status_code == 200:
                content = response.text.lower()

                # Check for DataDome captcha
                if 'datadome' in content or 'captcha' in content[:500]:
                    logger.warning("   ⚠️  Got DataDome captcha (proxy might be blocked)")
                    return False

                # Check if page loaded
                if 'busfor' in content:
                    logger.info("   ✅ busfor.by accessible through proxy")
                    return True
                else:
                    logger.warning("   ⚠️  Unexpected content")
                    return False
            else:
                logger.error(f"   ❌ Failed: HTTP {response.status_code}")
                return False

    except httpx.ProxyError as e:
        logger.error(f"   ❌ Proxy error: {e}")
        return False
    except httpx.TimeoutException:
        logger.error("   ❌ Timeout - proxy might be slow or unreachable")
        return False
    except Exception as e:
        logger.error(f"   ❌ Error: {e}")
        return False


async def test_parser_with_proxy(proxy_url: str):
    """Test busfor parser with proxy."""
    logger.info("\n" + "=" * 60)
    logger.info("Testing Busfor Parser with Proxy")
    logger.info("=" * 60)

    db = get_db()
    parser = BusforParser(proxy=proxy_url)
    agent = ScheduleFetchAgent(db, parsers=[parser])

    tomorrow = date.today() + timedelta(days=1)

    logger.info(f"\nFetching: Минск → Варшава on {tomorrow}")
    logger.info(f"Using proxy: {proxy_url}\n")

    try:
        count = await agent.fetch_and_store(
            origin="Минск",
            destination="Варшава",
            date_from=tomorrow,
            source="busfor"
        )

        if count > 0:
            logger.info(f"\n🎉 SUCCESS! Saved {count} schedules!")

            # Query back from database
            result = db.table("schedules").select("*").eq("origin", "Минск").eq("destination", "Варшава").limit(3).execute()

            if result.data:
                logger.info("\n📋 Sample schedules:")
                for i, schedule in enumerate(result.data, 1):
                    logger.info(f"\n  {i}. {schedule['origin']} → {schedule['destination']}")
                    logger.info(f"     Departure: {schedule['departure_time_utc']}")
                    logger.info(f"     Price: {schedule.get('price', 'N/A')} {schedule.get('currency', '')}")

            logger.info("\n✅ Parser is working correctly!")
            return True
        else:
            logger.warning("\n⚠️  No schedules fetched. Check logs above for errors.")
            return False

    except Exception as e:
        logger.error(f"\n✗ Parser failed: {e}", exc_info=True)
        return False


async def main():
    """Main test function."""
    print("""
╔═══════════════════════════════════════════════════════════╗
║  Proxy & Parser Test                                     ║
╠═══════════════════════════════════════════════════════════╣
║  This script will:                                       ║
║  1. Test proxy connection                                ║
║  2. Test busfor.by access through proxy                  ║
║  3. Test parser with proxy                               ║
╚═══════════════════════════════════════════════════════════╝
    """)

    # Get proxy from env
    proxy_url = os.getenv("BUSFOR_PROXY")

    if not proxy_url:
        logger.error("❌ BUSFOR_PROXY not set in environment!")
        logger.error("   Add it to .env file or export it:")
        logger.error("   export BUSFOR_PROXY=http://user:pass@host:port")
        return

    logger.info(f"Using proxy from BUSFOR_PROXY: {proxy_url}\n")

    # Test 1: Proxy connection
    proxy_works = await test_proxy_connection(proxy_url)

    if not proxy_works:
        logger.error("\n" + "=" * 60)
        logger.error("❌ Proxy test failed!")
        logger.error("=" * 60)
        logger.error("\nPossible issues:")
        logger.error("1. Proxy server is down")
        logger.error("2. Wrong credentials")
        logger.error("3. Firewall blocking connection")
        logger.error("4. Proxy IP is blocked by DataDome")
        logger.error("\nCheck:")
        logger.error("- Proxy server status: ssh to VPS and check systemctl status")
        logger.error("- Proxy logs on VPS")
        logger.error("- Firewall rules")
        return

    logger.info("\n✅ Proxy connection test passed!")

    # Test 2: Parser
    parser_works = await test_parser_with_proxy(proxy_url)

    if parser_works:
        logger.info("\n" + "=" * 60)
        logger.info("🎉 ALL TESTS PASSED!")
        logger.info("=" * 60)
        logger.info("\n✅ Proxy is working")
        logger.info("✅ Parser is working")
        logger.info("✅ Data is being saved to database")
        logger.info("\n🚀 You're ready to use the parser!")
    else:
        logger.warning("\n" + "=" * 60)
        logger.warning("⚠️  Parser test failed")
        logger.warning("=" * 60)
        logger.warning("\nProxy works, but parser failed.")
        logger.warning("Check logs above for details.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("\n\nInterrupted by user")
