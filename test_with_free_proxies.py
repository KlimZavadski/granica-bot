"""
Test busfor parser with free proxies from ProxyScrape.

This script:
1. Downloads free proxies from ProxyScrape API
2. Tests each proxy against busfor.by
3. Finds working proxy
4. Runs parser with working proxy
"""

import asyncio
import logging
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


async def fetch_free_proxies(protocol='http', timeout=5000, limit=50):
    """
    Fetch free proxies from ProxyScrape API.

    Args:
        protocol: http, socks4, or socks5
        timeout: proxy timeout in ms
        limit: max number of proxies to fetch

    Returns:
        List of proxy URLs
    """
    url = f"https://api.proxyscrape.com/v2/?request=displayproxies&protocol={protocol}&timeout={timeout}&country=all&ssl=all&anonymity=all"

    logger.info(f"Fetching {protocol} proxies from ProxyScrape...")

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url)
            response.raise_for_status()

            # Parse proxy list (format: ip:port\n)
            proxy_list = []
            for line in response.text.strip().split('\n'):
                line = line.strip()
                if line and ':' in line:
                    proxy_url = f"{protocol}://{line}"
                    proxy_list.append(proxy_url)
                    if len(proxy_list) >= limit:
                        break

            logger.info(f"✓ Found {len(proxy_list)} proxies")
            return proxy_list

    except Exception as e:
        logger.error(f"Failed to fetch proxies: {e}")
        return []


async def test_proxy(proxy_url, test_url="https://busfor.by"):
    """
    Test if proxy works with target site.

    Args:
        proxy_url: Proxy URL (e.g. "http://1.2.3.4:8080")
        test_url: URL to test against

    Returns:
        True if proxy works, False otherwise
    """
    try:
        async with httpx.AsyncClient(
            proxies={"http://": proxy_url, "https://": proxy_url},
            timeout=10.0,
            follow_redirects=True
        ) as client:
            response = await client.get(test_url)

            # Check if we got a real response (not captcha)
            if response.status_code == 200:
                content = response.text.lower()
                # Check if it's DataDome captcha page
                if 'datadome' in content or 'captcha' in content[:500]:
                    return False
                return True
            return False

    except Exception:
        return False


async def find_working_proxy(max_proxies=50):
    """
    Find a working proxy from ProxyScrape.

    Returns:
        Working proxy URL or None
    """
    logger.info("=" * 60)
    logger.info("Searching for working proxy...")
    logger.info("=" * 60)

    # Try HTTP proxies first
    proxies = await fetch_free_proxies(protocol='http', limit=max_proxies)

    if not proxies:
        logger.error("No proxies fetched")
        return None

    logger.info(f"\nTesting {len(proxies)} proxies against busfor.by...")
    logger.info("This may take a few minutes...\n")

    for i, proxy in enumerate(proxies, 1):
        logger.info(f"[{i}/{len(proxies)}] Testing {proxy}...")

        if await test_proxy(proxy):
            logger.info(f"✓ FOUND WORKING PROXY: {proxy}")
            return proxy
        else:
            logger.info(f"✗ Failed")

    logger.warning("No working proxies found in the list")
    return None


async def test_parser_with_proxy(proxy_url):
    """
    Test parser with given proxy.

    Args:
        proxy_url: Working proxy URL
    """
    logger.info("\n" + "=" * 60)
    logger.info("Testing Parser with Working Proxy")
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

            logger.info("\n✅ Parser is working! Add proxy to .env:")
            logger.info(f"   BUSFOR_PROXY={proxy_url}")
        else:
            logger.warning("\n⚠️ No schedules fetched. Check logs above.")

    except Exception as e:
        logger.error(f"\n✗ Parser failed: {e}", exc_info=True)


async def main():
    """Main function."""

    print("""
╔═══════════════════════════════════════════════════════════╗
║  Free Proxy Tester for Busfor.by Parser                  ║
╠═══════════════════════════════════════════════════════════╣
║  This script will:                                        ║
║  1. Download free proxies from ProxyScrape.com            ║
║  2. Test each proxy against busfor.by                     ║
║  3. Find working proxy (if available)                     ║
║  4. Test parser with working proxy                        ║
║                                                           ║
║  ⚠️  WARNING: Free proxies are unreliable!               ║
║     - May be slow                                         ║
║     - May be blocked by DataDome                          ║
║     - May stop working anytime                            ║
║                                                           ║
║  For production use, consider paid proxies:               ║
║  - Smartproxy ($75/month)                                 ║
║  - Webshare.io ($2.99/100 proxies)                       ║
╚═══════════════════════════════════════════════════════════╝
    """)

    # Find working proxy
    proxy = await find_working_proxy(max_proxies=50)

    if proxy:
        # Test parser with proxy
        await test_parser_with_proxy(proxy)
    else:
        logger.error("\n" + "=" * 60)
        logger.error("❌ No working proxies found!")
        logger.error("=" * 60)
        logger.error("\nOptions:")
        logger.error("1. Try again later (proxy list updates every minute)")
        logger.error("2. Try with more proxies (increase max_proxies)")
        logger.error("3. Use paid proxy service (Webshare.io, Smartproxy)")
        logger.error("4. Try VPN + run parser from your IP")
        logger.error("5. Parse alternative sources (FlixBus, Ecolines)")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("\n\nInterrupted by user")

