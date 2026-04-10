# -*- coding: utf-8 -*-
"""
===================================
通知发送层模块
===================================

提供各种通知发送服务
"""

import logging
import time

import requests

logger = logging.getLogger(__name__)


class RetryMixin:
    """Retry mixin for HTTP-based notification senders.

    Wraps network calls with exponential backoff on connection errors
    and timeouts. Application-level errors (wrong payload, bad auth)
    are NOT retried — only network-level failures are.
    """

    def _send_with_retry(self, send_func, max_retries=3, backoff_base=2):
        """Execute *send_func* with exponential backoff on network failures.

        Args:
            send_func: Zero-arg callable that performs the HTTP request
                       and returns a ``requests.Response``.
            max_retries: Total attempts before giving up (default 3).
            backoff_base: Base for exponential backoff (default 2,
                          giving waits of 1s, 2s, 4s …).

        Returns:
            The ``requests.Response`` on success.

        Raises:
            requests.ConnectionError: After *max_retries* failures.
            requests.Timeout: After *max_retries* failures.
        """
        last_exc = None
        for attempt in range(max_retries):
            try:
                return send_func()
            except (requests.ConnectionError, requests.Timeout) as e:
                last_exc = e
                if attempt == max_retries - 1:
                    break
                wait = backoff_base ** attempt
                logger.warning(
                    "Network error (attempt %d/%d): %s, retrying in %ds",
                    attempt + 1, max_retries, e, wait,
                )
                time.sleep(wait)
        raise last_exc


from .astrbot_sender import AstrbotSender
from .custom_webhook_sender import CustomWebhookSender
from .discord_sender import DiscordSender
from .email_sender import EmailSender
from .feishu_sender import FeishuSender
from .pushover_sender import PushoverSender
from .pushplus_sender import PushplusSender
from .serverchan3_sender import Serverchan3Sender
from .slack_sender import SlackSender
from .telegram_sender import TelegramSender
from .wechat_sender import WechatSender, WECHAT_IMAGE_MAX_BYTES
