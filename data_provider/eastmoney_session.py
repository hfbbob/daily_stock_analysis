# -*- coding: utf-8 -*-
"""
EastmoneySession - Scoped session wrapper for Eastmoney API requests.

Replaces the global monkey-patch with a proper Session subclass that:
- Rotates User-Agent headers
- Injects NID auth tokens from AuthCache
- Adds configurable random delays between requests
- Only applies protection to eastmoney target domains
"""

import hashlib
import logging
import os
import random
import secrets
import threading
import time
import uuid
from urllib.parse import urlparse

import requests
from fake_useragent import UserAgent

logger = logging.getLogger(__name__)


class AuthCache:
    """Thread-safe cache for Eastmoney NID auth tokens."""

    def __init__(self, ttl: int = 20):
        self.data: str | None = None
        self.expire_at: float = 0
        self.lock = threading.Lock()
        self.ttl = ttl

    def get_or_refresh(self, user_agent: str) -> str | None:
        """Get cached NID or fetch a new one."""
        now = time.time()
        if self.data and now < self.expire_at:
            return self.data

        with self.lock:
            # Double-check after acquiring lock
            if self.data and now < self.expire_at:
                return self.data

            try:
                nid = self._fetch_nid(user_agent)
                return nid
            except Exception:
                # On failure, set a long expire to avoid spamming
                self.data = None
                self.expire_at = now + 5 * 60
                return None

    def _fetch_nid(self, user_agent: str) -> str | None:
        """Fetch NID token from Eastmoney auth endpoint."""
        url = "https://anonflow2.eastmoney.com/backend/api/webreport"
        screen_resolution = random.choice(['1920X1080', '2560X1440', '3840X2160'])
        payload = {
            "osPlatform": "Windows",
            "sourceType": "WEB",
            "osversion": "Windows 10.0",
            "language": "zh-CN",
            "timezone": "Asia/Shanghai",
            "webDeviceInfo": {
                "screenResolution": screen_resolution,
                "userAgent": user_agent,
                "canvasKey": self._generate_uuid_md5(),
                "webglKey": self._generate_uuid_md5(),
                "fontKey": self._generate_uuid_md5(),
                "audioKey": self._generate_uuid_md5(),
            },
        }
        headers = {
            'Cookie': f'st_nvi={self._generate_st_nvi()}',
            'Content-Type': 'application/json',
        }

        response = requests.post(url, json=payload, headers=headers, timeout=30)
        response.raise_for_status()

        data = response.json()
        nid = data['data']['nid']

        self.data = nid
        self.expire_at = time.time() + self.ttl
        return nid

    @staticmethod
    def _generate_uuid_md5() -> str:
        """Generate MD5 hash of a UUID."""
        unique_id = str(uuid.uuid4())
        return hashlib.md5(unique_id.encode('utf-8')).hexdigest()

    @staticmethod
    def _generate_st_nvi() -> str:
        """Generate st_nvi value for auth request."""
        hash_length = 4
        random_str = ''.join(
            secrets.choice("useandom-26T198340PX75pxJACKVERYMINDBUSHWOLF_GQZbfghjklqvwyzrict")
            for _ in range(21)
        )
        hash_prefix = hashlib.sha256(random_str.encode('utf-8')).hexdigest()[:hash_length]
        return random_str + hash_prefix


# Target domains for Eastmoney protection
_EASTMONEY_TARGET_DOMAINS = (
    "fund.eastmoney.com",
    "push2.eastmoney.com",
    "push2his.eastmoney.com",
)


def _is_target_domain(url: str) -> bool:
    """Check if URL belongs to Eastmoney target domains."""
    if not url:
        return False
    try:
        parsed = urlparse(url)
        hostname = parsed.hostname or ""
    except Exception:
        # Fallback: simple substring check for malformed URLs
        hostname = url
    return any(d in hostname for d in _EASTMONEY_TARGET_DOMAINS)


class EastmoneySession(requests.Session):
    """Custom session for Eastmoney API requests with built-in protection.

    Usage:
        session = EastmoneySession(delay_min=1.0, delay_max=4.0)
        resp = session.get("https://push2.eastmoney.com/api/qt/stock/kline/get")

    Features:
        - Automatic User-Agent rotation
        - NID auth token injection and caching
        - Configurable random delay between requests
        - Domain filtering (only applies protection to eastmoney domains)
    """

    def __init__(self, delay_min: float = 1.0, delay_max: float = 4.0):
        super().__init__()
        self._delay_min = max(0.0, delay_min)
        self._delay_max = max(delay_min, delay_max)
        self._ua = UserAgent()
        self._auth_cache = AuthCache()

    def request(self, method, url, **kwargs):  # noqa: ANN001, ANN002, ANN003
        """Override request to inject protection for Eastmoney domains."""
        if not _is_target_domain(url):
            return super().request(method, url, **kwargs)

        # Rotate User-Agent
        user_agent = self._ua.random

        # Prepare headers without destroying caller's headers
        headers = kwargs.get("headers", {})
        headers["User-Agent"] = user_agent

        # Inject NID auth token
        nid = self._auth_cache.get_or_refresh(user_agent)
        if nid:
            headers["Cookie"] = f"nid18={nid}"

        kwargs["headers"] = headers

        # Random delay to reduce rate-limit risk
        sleep_time = random.uniform(self._delay_min, self._delay_max)
        time.sleep(sleep_time)

        return super().request(method, url, **kwargs)


def _apply_global_patch(delay_min: float = 1.0, delay_max: float = 4.0):
    """Apply a temporary global monkey-patch for backward compatibility.

    This replaces requests.Session.request with a wrapper that delegates
    to EastmoneySession logic. Use only for third-party libraries that
    cannot accept a custom session instance.

    Returns a cleanup function to restore the original behavior.
    """
    original_request = requests.Session.request

    def patched_request(self, method, url, **kwargs):
        if not _is_target_domain(url):
            return original_request(self, method, url, **kwargs)

        ua = UserAgent()
        user_agent = ua.random

        headers = kwargs.get("headers", {})
        headers["User-Agent"] = user_agent

        auth_cache = AuthCache()
        nid = auth_cache.get_or_refresh(user_agent)
        if nid:
            headers["Cookie"] = f"nid18={nid}"
        kwargs["headers"] = headers

        sleep_time = random.uniform(delay_min, delay_max)
        time.sleep(sleep_time)

        return original_request(self, method, url, **kwargs)

    requests.Session.request = patched_request

    def cleanup():
        """Restore the original requests.Session.request."""
        if requests.Session.request is patched_request:
            requests.Session.request = original_request

    return cleanup
