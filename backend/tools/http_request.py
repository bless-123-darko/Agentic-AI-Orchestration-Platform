import ipaddress
import re
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field
import httpx


class HttpRequestInput(BaseModel):
    method: str = Field(default="GET", description="HTTP method")
    url: str = Field(description="Full URL")
    headers: dict = Field(default_factory=dict, description="Optional headers")
    body: str | None = Field(default=None, description="Optional body for POST/PUT")


_BLOCKED_PREFIXES = [
    "127.0.0.0/8",
    "10.0.0.0/8",
    "192.168.0.0/16",
    "169.254.0.0/16",
]
_BLOCKED_NETS = [ipaddress.ip_network(p) for p in _BLOCKED_PREFIXES]


def _blocked_url(url: str) -> bool:
    try:
        from urllib.parse import urlparse
        parsed = urlparse(url)
        host = parsed.hostname or ""
        if re.match(r"^[\d.]+$", host):
            ip = ipaddress.ip_address(host)
            for net in _BLOCKED_NETS:
                if ip in net:
                    return True
        if host in ("localhost",):
            return True
    except Exception:
        pass
    return False


class HttpRequestTool(BaseTool):
    name = "http_request"
    description = "Make an HTTP request. Method, URL, optional headers and body. Internal IPs are blocked."
    args_schema = HttpRequestInput

    def _run(self, method: str = "GET", url: str = "", headers: dict | None = None, body: str | None = None) -> str:
        if _blocked_url(url):
            return '{"error": "Blocked: internal or private IP"}'
        h = headers or {}
        with httpx.Client(timeout=30.0) as client:
            resp = client.request(method, url, headers=h, content=body)
        return f"status={resp.status_code}\nbody={resp.text}"
