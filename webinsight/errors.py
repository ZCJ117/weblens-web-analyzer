"""User-facing error hierarchy for WebLens."""
from __future__ import annotations


class WebLensError(Exception):
    def __init__(self, message: str, suggestion: str = "") -> None:
        super().__init__(message)
        self.message = message
        self.suggestion = suggestion


class InvalidURLError(WebLensError):
    pass


class BlockedURLError(WebLensError):
    pass


class FetchError(WebLensError):
    pass


class UnsupportedContentError(WebLensError):
    pass


class ContentTooLargeError(WebLensError):
    pass


class EmptyContentError(WebLensError):
    pass
