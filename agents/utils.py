"""
Utility functions for agents.
"""

import logging
from functools import wraps
from typing import Callable, TypeVar, Any

# Tenacity is optional - install with: pip install tenacity
try:
    from tenacity import (
        retry,
        stop_after_attempt,
        wait_exponential,
        retry_if_exception_type,
        before_sleep_log
    )
    TENACITY_AVAILABLE = True
except ImportError:
    TENACITY_AVAILABLE = False
    retry = None

logger = logging.getLogger(__name__)

T = TypeVar('T')


def retry_on_failure(
    max_attempts: int = 3,
    exceptions: tuple = (Exception,)
) -> Callable:
    """
    Decorator for retrying failed operations.

    Args:
        max_attempts: Maximum number of retry attempts
        exceptions: Tuple of exception types to retry on

    Returns:
        Decorated function

    Example:
        @retry_on_failure(max_attempts=3)
        async def fetch_data():
            ...
    """
    if not TENACITY_AVAILABLE:
        logger.warning("tenacity not installed, retry logic disabled")
        # Return identity decorator
        def decorator(func):
            return func
        return decorator

    return retry(
        stop=stop_after_attempt(max_attempts),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(exceptions),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True
    )


def validate_route(origin: str, destination: str) -> bool:
    """
    Validate route parameters.

    Args:
        origin: Origin city
        destination: Destination city

    Returns:
        True if valid

    Raises:
        ValueError: If route is invalid
    """
    if not origin or not destination:
        raise ValueError("Origin and destination must not be empty")

    if origin == destination:
        raise ValueError("Origin and destination must be different")

    return True


def normalize_currency(currency: str) -> str:
    """
    Normalize currency code.

    Args:
        currency: Currency string

    Returns:
        Normalized 3-letter code
    """
    currency_map = {
        "руб": "BYN",
        "byn": "BYN",
        "pln": "PLN",
        "zł": "PLN",
        "eur": "EUR",
        "€": "EUR",
        "usd": "USD",
        "$": "USD",
    }

    normalized = currency.strip().lower()
    return currency_map.get(normalized, "BYN")
