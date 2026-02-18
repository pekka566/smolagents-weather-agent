# Weather Agent - Timing Decorator

"""
Add this to measure individual tool execution times
"""

import time
import functools
import logging

logger = logging.getLogger(__name__)

def timed_tool(func):
    """Decorator to measure tool execution time"""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.time()
        logger.info(f"[TIMING] {func.__name__} - Started")
        
        try:
            result = func(*args, **kwargs)
            elapsed = time.time() - start
            logger.info(f"[TIMING] {func.__name__} - Completed in {elapsed:.3f}s")
            return result
        except Exception as e:
            elapsed = time.time() - start
            logger.error(f"[TIMING] {func.__name__} - Failed after {elapsed:.3f}s: {e}")
            raise
    
    return wrapper

# Usage:
# @tool
# @timed_tool
# def get_current_weather() -> dict:
#     ...
