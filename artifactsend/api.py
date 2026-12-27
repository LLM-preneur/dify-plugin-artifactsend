"""Calls to the ArtifactSend API (https://artifactsend.com/developers) and nothing else.

The key goes only to BASE_URL. It is never put in an error, a log line or a result.
"""

import re
from collections.abc import Mapping
from typing import Any

import requests

BASE_URL = "https://artifactsend.com"
READ_TIMEOUT = 30
WRITE_TIMEOUT = 120  # an Office file is turned into pages before the answer comes back


class ArtifactSendError(Exception):
    """Something the person who built the app can act on. The message is shown to them as it is."""

    def __init__(self, message: str, status: int = 0) -> None:
        super().__init__(message)
        self.status = status


class ArtifactSend:
    def __init__(self, credentials: Mapping[str, Any]) -> None:
        key = str(credentials.get("api_key") or "").strip()
        if not re.fullmatch(r"as_[A-Za-z0-9_-]+", key):
            raise ArtifactSendError(
                "This does not look like an ArtifactSend API key. It starts with as_. "
                "Make one in ArtifactSend under API."
            )
        self._headers = {"Authorization": f"Bearer {key}", "X-Client": "dify", "Accept": "application/json"}

    def call(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        data: bytes | None = None,
    ) -> dict[str, Any]:
        headers = {**self._headers, "Content-Type": "application/octet-stream"} if data is not None else self._headers
        try:
            # Redirects are not followed, so the key can never travel to another address.
            r = requests.request(
                method,
                f"{BASE_URL}/api/v1{path}",
                headers=headers,
                params=params,
                json=body,
                data=data,
                timeout=(10, READ_TIMEOUT if method == "GET" else WRITE_TIMEOUT),
                allow_redirects=False,
            )
        except requests.Timeout:
            after = "" if method == "GET" else " It may still have gone through, so check List Links before you try again."
            raise ArtifactSendError(f"ArtifactSend took too long to answer.{after}") from None
        except requests.RequestException:
            raise ArtifactSendError(
                "Could not reach ArtifactSend. Check that your Dify server can open https://artifactsend.com."
            ) from None
        try:
            answer = r.json()
        except ValueError:
            answer = None
        if 200 <= r.status_code < 300 and isinstance(answer, dict):
            return answer
        error = answer.get("error") if isinstance(answer, dict) else None
        message = error.get("message") if isinstance(error, dict) else None
        raise ArtifactSendError(str(message or f"ArtifactSend answered {r.status_code}. Try again."), r.status_code)

    def on_link(
        self, method: str, value: Any, action: str = "", body: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """A call on one link, named by its address or its id."""
        ref = link_ref(value)
        try:
            return self.call(method, f"/links/{ref}{action}", body)
        except ArtifactSendError as e:
            # The API finds a link by its id or short address. A link with a name of its own
            # (artifactsend.com/d/q3-report) is found through the list.
            if e.status != 404:
                raise
            rows = self.call("GET", "/artifacts", params={"limit": 200}).get("data") or []
            link_id = next((r["id"] for r in rows if r.get("linkName") and r["linkName"] == ref.lower()), None)
            if not link_id:
                raise
        return self.call(method, f"/links/{link_id}{action}", body)


def link_ref(value: Any) -> str:
    """The part the API takes, from "https://artifactsend.com/d/ab12cd34", "ab12cd34" or a link id."""
    text = str(value or "").strip()
    if re.search(r"/r/[A-Za-z0-9_-]+", text):
        raise ArtifactSendError("This is a data room. These tools work with the link of a single file or page.")
    m = re.search(r"/(?:d|e|app/l)/([A-Za-z0-9_-]+)", text)
    if m:
        return m.group(1)
    if re.fullmatch(r"[A-Za-z0-9_-]{1,64}", text):
        return text
    raise ArtifactSendError("Link must be an ArtifactSend link such as https://artifactsend.com/d/ab12cd34, or its id.")
