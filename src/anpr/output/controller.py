"""Access-point controller webhook client.

On an allow decision the server POSTs an open command to the controller URL with
a strict timeout + bounded retries, fired OFF the live recognition path so a slow
controller never stalls ingest (research/PITFALLS.md integration gotcha). The
controller URL is validated against an allowlist to prevent SSRF (#11).
"""

from __future__ import annotations

import threading
from typing import Optional
from urllib.parse import urlparse

from ..config import ControllerConfig


def url_allowed(url: str, allowlist: list[str]) -> bool:
    """Validate a controller URL: http(s) scheme required; if `allowlist` is
    non-empty, the host must be in it."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False
    if allowlist:
        return parsed.hostname in allowlist
    return True


class Controller:
    def __init__(self, config: ControllerConfig, allowlist: Optional[list[str]] = None) -> None:
        self.config = config
        self.allowlist = allowlist or []
        if not url_allowed(config.url, self.allowlist):
            raise ValueError(f"Controller URL not allowed: {config.url}")

    def fire_async(self, *, plate: str, camera: str, decision: str) -> threading.Thread:
        """Fire the webhook in a background thread; returns the thread (joinable
        in tests). The live path does not wait on it."""
        t = threading.Thread(
            target=self._fire, kwargs={"plate": plate, "camera": camera, "decision": decision},
            daemon=True,
        )
        t.start()
        return t

    def _fire(self, *, plate: str, camera: str, decision: str) -> bool:
        import httpx  # lazy

        body = self.config.payload_template.format(plate=plate, camera=camera, decision=decision)
        attempts = self.config.max_retries + 1
        for i in range(attempts):
            try:
                resp = httpx.post(
                    self.config.url,
                    content=body,
                    headers={"Content-Type": "application/json"},
                    timeout=self.config.timeout_seconds,
                )
                if resp.status_code < 500:
                    return resp.status_code < 400
            except Exception:
                if i == attempts - 1:
                    return False
        return False
