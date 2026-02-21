from urllib.parse import urlparse


def is_valid_url(value: str) -> bool:
    if not value:
        return False

    try:
        parsed = urlparse(value.strip())
        return bool(parsed.scheme and parsed.netloc)
    except Exception:
        return False