"""
Test busfor parser with GimmeProxy API.

GimmeProxy provides fresh, verified proxies through REST API.
This should be more reliable than static proxy lists.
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


async def get_gimmeproxy(
    country=None,
    protocol='http',
    anonymity_level=1,
    max_retries=5
):
    """
    Get proxy from GimmeProxy API.

    Args:
        country: Country code (e.g. 'US', 'DE', 'PL')
        protocol: 'http', 'socks4', or 'socks5'
        anonymity_level: 0 (transparent), 1 (anonymous), 2 (elite)
        max_retries: Number of retries if first proxy doesn't work

    Returns:
        List of proxy URLs
    """
    api_url = "https://gimmeproxy.com/api/getProxy"

    # Build query parameters
    params = {
        'protocol': protocol,
        'anonymityLevel': anonymity_level,
        'supportsHttps': 'true',
        'minSpeed': 1000,  # Min 1MB/s
    }

    if country:
        params['country'] = country

    proxies = []

    logger.info(f"Requesting {max_retries} proxies from GimmeProxy API...")
    logger.info(f"  Protocol: {protocol}")
    logger.info(f"  Anonymity: {anonymity_level}")
    if country:
        logger.info(f"  Country: {country}")

    async with httpx.AsyncClient(timeout=30.0) as client:
        for i in range(max_retries):
            try:
                logger.info(f"\n[{i+1}/{max_retries}] Requesting proxy...")

                response = await client.get(api_url, params=params)
                response.raise_for_status()

                data = response.json()

                # Extract proxy info
                ip = data.get('ip')
                port = data.get('port')
                protocol_type = data.get('protocol', protocol)
                country_code = data.get('country', 'Unknown')
                speed = data.get('speed', 0)

                if ip and port:
                    proxy_url = f"{protocol_type}://{ip}:{port}"
                    proxies.append(proxy_url)

                    logger.info(f"  ✓ Got proxy: {ip}:{port}")
                    logger.info(f"    Country: {country_code}")
                    logger.info(f"    Speed: {speed} KB/s")
                else:
                    logger.warning(f"  ✗ Invalid response: {data}")

                # Wait a bit before next request
                await asyncio.sleep(1)

            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429:
                    logger.warning(f"  ⚠️ Rate limit hit, waiting 5 seconds...")
                    await asyncio.sleep(5)
                else:
                    logger.error(f"  ✗ HTTP error {e.response.status_code}")
            except Exception as e:
                logger.error(f"  ✗ Error: {e}")

    logger.info(f"\n✓ Received {len(proxies)} proxies from GimmeProxy")
    return proxies


async def test_proxy_on_busfor(proxy_url):
    """
    Test if proxy works with busfor.by.

    Args:
        proxy_url: Proxy URL to test

    Returns:
        True if proxy works, False otherwise
    """
    try:
        logger.info(f"  Testing {proxy_url} on busfor.by...")

        async with httpx.AsyncClient(
            proxies={"http://": proxy_url, "https://": proxy_url},
            timeout=15.0,
            follow_redirects=True
        ) as client:
            response = await client.get("https://busfor.by")

            if response.status_code == 200:
                content = response.text.lower()

                # Check if it's DataDome captcha
                if 'datadome' in content or 'captcha' in content[:500]:
                    logger.info(f"  ✗ Got DataDome captcha")
                    return False

                # Check if page loaded properly
                if 'busfor' in content:
                    logger.info(f"  ✓ WORKS! Page loaded successfully")
                    return True
                else:
                    logger.info(f"  ✗ Unexpected content")
                    return False
            else:
                logger.info(f"  ✗ HTTP {response.status_code}")
                return False

    except Exception as e:
        logger.info(f"  ✗ Error: {str(e)[:100]}")
        return False


async def find_working_gimmeproxy():
    """
    Find working proxy from GimmeProxy API.

    Returns:
        Working proxy URL or None
    """
    logger.info("=" * 60)
    logger.info("Searching for working proxy via GimmeProxy")
    logger.info("=" * 60)

    # Try different strategies
    strategies = [
        # Strategy 1: European proxies (closer to Belarus)
        {'country': 'PL', 'name': 'Poland'},  # Poland - closest
        {'country': 'DE', 'name': 'Germany'},
        {'country': 'FR', 'name': 'France'},

        # Strategy 2: Elite proxies without country filter
        {'anonymity_level': 2, 'name': 'Elite (any country)'},

        # Strategy 3: Any country, anonymous
        {'name': 'Any country'},
    ]

    for strategy in strategies:
        strategy_name = strategy.pop('name')
        logger.info(f"\n🔍 Strategy: {strategy_name}")

        # Get proxies for this strategy
        proxies = await get_gimmeproxy(**strategy, max_retries=3)

        if not proxies:
            logger.warning(f"  No proxies received")
            continue

        # Test each proxy
        for proxy in proxies:
            if await test_proxy_on_busfor(proxy):
                logger.info(f"\n🎉 FOUND WORKING PROXY!")
                logger.info(f"   {proxy}")
                return proxy

    logger.warning("\n❌ No working proxies found")
    return None


async def test_parser_with_gimmeproxy():
    """
    Full test: get proxy from GimmeProxy and test parser.
    """
    print("""
╔═══════════════════════════════════════════════════════════╗
║  GimmeProxy API Test for Busfor.by Parser                ║
╠═══════════════════════════════════════════════════════════╣
║  GimmeProxy provides fresh, verified proxies via API.    ║
║  Should be more reliable than static proxy lists.        ║
║                                                           ║
║  Testing strategy:                                        ║
║  1. Get proxies from European countries (closer)         ║
║  2. Try elite proxies (best anonymity)                   ║
║  3. Try any available proxy                              ║
║                                                           ║
║  Each proxy is tested against busfor.by before use.      ║
╚═══════════════════════════════════════════════════════════╝
    """)

    # Find working proxy
    proxy = await find_working_gimmeproxy()

    if not proxy:
        logger.error("\n" + "=" * 60)
        logger.error("❌ No working proxies found via GimmeProxy")
        logger.error("=" * 60)
        logger.error("\nPossible reasons:")
        logger.error("1. All GimmeProxy proxies are blocked by DataDome")
        logger.error("2. Rate limit hit (try again in a few minutes)")
        logger.error("3. GimmeProxy service is down")
        logger.error("\nNext options:")
        logger.error("1. Try VPN + run parser from your IP")
        logger.error("2. Use Webshare.io (10 free proxies)")
        logger.error("3. Parse FlixBus directly (I can create parser)")
        logger.error("4. Buy residential proxies (Smartproxy, Brightdata)")
        return

    # Test parser with found proxy
    logger.info("\n" + "=" * 60)
    logger.info("Testing Parser with Working Proxy")
    logger.info("=" * 60)

    db = get_db()
    parser = BusforParser(proxy=proxy)
    agent = ScheduleFetchAgent(db, parsers=[parser])

    tomorrow = date.today() + timedelta(days=1)

    logger.info(f"\nFetching: Минск → Варшава on {tomorrow}")
    logger.info(f"Using proxy: {proxy}\n")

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

            logger.info("\n✅ Parser is working!")
            logger.info("\n💡 To use permanently, add to .env:")
            logger.info(f"   BUSFOR_PROXY={proxy}")
            logger.info("\n⚠️  Note: GimmeProxy IPs change, so this exact proxy may not work later.")
            logger.info("   Consider using Webshare.io or Smartproxy for stable proxies.")
        else:
            logger.warning("\n⚠️ No schedules fetched. Check logs above for errors.")

    except Exception as e:
        logger.error(f"\n✗ Parser failed: {e}", exc_info=True)


if __name__ == "__main__":
    try:
        asyncio.run(test_parser_with_gimmeproxy())
    except KeyboardInterrupt:
        logger.info("\n\nInterrupted by user")

