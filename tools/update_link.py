from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from artifactsend.api import ArtifactSend, ArtifactSendError
from artifactsend.results import link_messages
from artifactsend.settings import allow_list, expiry, mode, text

SAME = ("", "unchanged")


class UpdateLinkTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        body = changes(tool_parameters)
        api = ArtifactSend(self.runtime.credentials)
        link = api.on_link("PATCH", tool_parameters.get("link"), body=body)
        yield from link_messages(self, link, "Changed the link to")


def changes(p: dict[str, Any]) -> dict[str, Any]:
    """Only what the person asked to change. Everything else on the link stays as it is."""
    door: dict[str, Any] = {}
    if text(p.get("access")) not in SAME:
        door["mode"] = mode(p["access"])
    only = text(p.get("allow_only"))
    if only.lower() == "anyone":
        door["allow"] = []
    elif only:
        door.update(mode="verified", allow=allow_list(only))
    ends = text(p.get("expires_on"))
    if ends.lower() == "never":
        door["expiresAt"] = None
    elif ends:
        door["expiresAt"] = expiry(ends)
    downloads = on_off(p.get("downloads"), "Downloads")
    if downloads is not None:
        door["download"] = downloads
    body: dict[str, Any] = {"access": door} if door else {}
    status = on_off(p.get("status"), "Link Is")
    if status is not None:
        body["disabled"] = not status
    if not body:
        raise ArtifactSendError("Nothing to change. Fill in at least one setting.")
    return body


def on_off(value: Any, label: str) -> bool | None:
    chosen = text(value).lower()
    if chosen in SAME:
        return None
    if chosen not in ("on", "off"):
        raise ArtifactSendError(f"{label} must be on, off or unchanged.")
    return chosen == "on"
