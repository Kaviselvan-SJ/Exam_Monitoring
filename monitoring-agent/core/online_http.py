"""Validate online API destinations before sending credentials or evidence."""
import os
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener


DEFAULT_API_URL = "https://exam-monitoring-api.onrender.com/api/v1"


def student_api_url() -> str:
    """Allow managed installations to override the hosted exam server."""
    url = os.environ.get("BACKEND_URL", "").strip().rstrip("/") or DEFAULT_API_URL
    return url.removesuffix("/events")


class RejectRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_opener = build_opener(RejectRedirects())


def open_online_request(request, *, timeout):
    url = urlsplit(request.full_url)
    is_loopback = url.hostname in {"127.0.0.1", "localhost", "::1"}
    if (not url.hostname or url.username is not None or url.password is not None
            or (url.scheme != "https" and not (is_loopback and url.scheme == "http"))):
        raise ValueError("The exam server must use HTTPS outside localhost")
    return _opener.open(request, timeout=timeout)
