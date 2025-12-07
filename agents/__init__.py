"""
Autonomous agents for GranicaBot.

Agents handle background processing, analytics, scraping, notifications,
and geolocation inference. See AGENTS.md for full specification.
"""

from .schedule_fetcher import ScheduleFetchAgent

__all__ = ["ScheduleFetchAgent"]
