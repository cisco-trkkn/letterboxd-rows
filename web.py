"""One download function, which tries again when a connection drops."""
import http.client
import time
import urllib.error
import urllib.request

def read(url, tries=3, wait=5):
    request = urllib.request.Request(url, headers={"User-Agent": "letterboxd-rows/1.0"})
    for attempt in range(1, tries + 1):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.read()
        except urllib.error.HTTPError:
            raise  # the site answered; asking again will not change that
        except (OSError, http.client.HTTPException) as error:
            if attempt == tries:
                raise ConnectionError(f"gave up after {tries} tries: {type(error).__name__}") from None
            time.sleep(wait)
