"""aioimmich constants."""

import asyncio
import logging

import aiohttp

LOGGER = logging.getLogger(__package__)

CACHE_MAX_ENTRIES = 32
CACHE_MAX_RESPONSE_SIZE = 64 * 1024  # bytes of JSON body

CONNECT_ERRORS = (
    aiohttp.ClientError,
    asyncio.TimeoutError,
    OSError,
)
