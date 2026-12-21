"""Small retry helper with exponential backoff. Only transient errors are retried."""
import time
from typing import Callable, TypeVar

T = TypeVar("T")


def transient_errors() -> tuple[type[BaseException], ...]:
    """Network trouble, rate limits, timeouts and server-side (5xx) errors. Never auth or bad-request errors."""
    import anthropic
    return (anthropic.APIConnectionError, anthropic.APITimeoutError, anthropic.RateLimitError, anthropic.InternalServerError)


def with_retries(fn: Callable[[], T], *, attempts: int = 3, base_delay: float = 1.0,
                 retry_on: tuple[type[BaseException], ...] | None = None, sleep: Callable[[float], None] = time.sleep) -> T:
    retry_on = retry_on or transient_errors()
    last: BaseException | None = None
    for i in range(attempts):
        try:
            return fn()
        except retry_on as e:
            last = e
            if i < attempts - 1:
                sleep(base_delay * (2 ** i))
    raise last  # type: ignore[misc]
