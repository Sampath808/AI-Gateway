import time
import functools
from .exception_handler import GatewayException

def with_retry(max_retries: int = 3, initial_delay: float = 1.0, backoff_factor: float = 2.0):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            delay = initial_delay
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except GatewayException as e:
                    if not e.retryable or attempt == max_retries:
                        raise e
                    time.sleep(delay)
                    delay *= backoff_factor
                except Exception as e:
                    if attempt == max_retries:
                        raise e
                    time.sleep(delay)
                    delay *= backoff_factor
        return wrapper
    return decorator
