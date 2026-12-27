import base64
import mimetypes
import re
from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from dify_plugin.file.file import File

from artifactsend.api import ArtifactSend, ArtifactSendError
from artifactsend.results import link_messages
from artifactsend.settings import new_door, text

MAX_BYTES = 50 * 1024 * 1024
IN_ONE_REQUEST = 8 * 1024 * 1024  # larger files go up in parts, so they are never held in memory several times over


class ShareFileTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        p = tool_parameters
        file, url = p.get("file") or None, text(p.get("url"))
        if bool(file) == bool(url):
            raise ArtifactSendError("Fill in File or Web Address, one of the two.")
        body: dict[str, Any] = {"access": new_door(p)}
        for name in ("title", "folder"):
            if text(p.get(name)):
                body[name] = text(p[name])
        api = ArtifactSend(self.runtime.credentials)
        if url:
            # Only passed on. ArtifactSend opens the address itself and refuses private networks.
            if not re.match(r"https?://[^\s/]+", url, re.IGNORECASE):
                raise ArtifactSendError("Web Address must be a public address that starts with https://.")
            body["url"] = url
        else:
            body["file"] = upload(api, file, text(p.get("file_name")))
        yield from link_messages(self, api.call("POST", "/artifacts", body), "Shared")


def upload(api: ArtifactSend, file: File, given: str) -> dict[str, str]:
    """The file as the API takes it, inside the request or sent ahead in parts."""
    too_big = ArtifactSendError("This file is over 50 MB. Put its download address in Web Address instead.")
    if (file.size or 0) > MAX_BYTES:
        raise too_big
    name = file_name(file, given)
    try:
        blob = file.blob
    except Exception:  # the SDK's message holds the file's signed address, so it is not shown
        raise ArtifactSendError(
            "Could not read the file from Dify. If you host Dify yourself, check that FILES_URL is an address "
            "the plugin can reach."
        ) from None
    if not blob:
        raise ArtifactSendError("This file is empty.")
    if len(blob) > MAX_BYTES:
        raise too_big
    if len(blob) <= IN_ONE_REQUEST:
        return {"name": name, "base64": base64.b64encode(blob).decode()}
    up = api.call("POST", "/uploads", {"name": name, "sizeBytes": len(blob)})
    size = up["partBytes"]
    for n in range(up["parts"]):
        api.call("PUT", f"/uploads/{up['id']}/parts/{n}", data=blob[n * size : (n + 1) * size])
    return {"name": name, "upload": up["id"]}


def file_name(file: File, given: str) -> str:
    """The name with its extension, which is how ArtifactSend knows what the file is."""
    name = given or file.filename or "file"
    if re.search(r"\.[A-Za-z0-9]{2,5}$", name):
        return name
    ext = (file.extension or "").lstrip(".") or (mimetypes.guess_extension(file.mime_type or "") or "").lstrip(".")
    if not ext:
        raise ArtifactSendError("Say what kind of file this is. Fill in File Name with its extension, such as deck.pdf.")
    return f"{name}.{ext}"
