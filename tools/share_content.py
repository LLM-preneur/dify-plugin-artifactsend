from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from artifactsend.api import ArtifactSend, ArtifactSendError
from artifactsend.content import clean
from artifactsend.results import link_messages
from artifactsend.settings import new_door, text


class ShareContentTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        p = tool_parameters
        content, fmt = clean(str(p.get("content") or ""), text(p.get("format")) or "markdown")
        if not content:
            raise ArtifactSendError("Content is empty. Map the text from an earlier step into it.")
        if fmt not in ("markdown", "html"):
            raise ArtifactSendError("Format must be markdown or html.")
        body: dict[str, Any] = {fmt: content, "access": new_door(p)}
        for name in ("title", "folder"):
            if text(p.get(name)):
                body[name] = text(p[name])
        link = ArtifactSend(self.runtime.credentials).call("POST", "/artifacts", body)
        yield from link_messages(self, link, "Shared")
