import logging

logger = logging.getLogger(__name__)


def eastmoney_patch():
    """Deprecated: use data_provider.eastmoney_session instead.

    This function now applies a global monkey-patch for backward compatibility
    with legacy callers.  New code should create an EastmoneySession directly
    or use _apply_global_patch() from data_provider.eastmoney_session for
    third-party library integration.

    The global patch intercepts requests.Session.request() for all Eastmoney
    target domains (fund.eastmoney.com, push2.eastmoney.com,
    push2his.eastmoney.com) and injects User-Agent rotation, NID auth tokens,
    and random delays.

    DEPRECATED: This function will be removed in a future release.
    """
    import warnings

    warnings.warn(
        "eastmoney_patch() is deprecated. "
        "Use data_provider.eastmoney_session.EastmoneySession for direct usage, "
        "or data_provider.eastmoney_session._apply_global_patch() for third-party libraries.",
        DeprecationWarning,
        stacklevel=2,
    )
    from data_provider.eastmoney_session import _apply_global_patch

    _apply_global_patch()
