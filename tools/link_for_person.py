from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from artifactsend.api import ArtifactSend, ArtifactSendError
from artifactsend.report import quoted
from artifactsend.results import link_messages
from artifactsend.settings import EMAIL, text, truthy


class LinkForPersonTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        p = tool_parameters
        name, email, only_them = text(p.get("name")), text(p.get("email")), truthy(p.get("only_them"))
        if not name and not email:
            raise ArtifactSendError("Who is it for? Fill in Name or Email.")
        if email and not EMAIL.fullmatch(email):
            raise ArtifactSendError("Email must be one full email address, such as dana@example.com.")
        if only_them and not email:
            raise ArtifactSendError("Fill in Email, so that only this person can open the link.")
        api = ArtifactSend(self.runtime.credentials)
        file = api.on_link("GET", p.get("link"))
        body: dict[str, Any] = {k: v for k, v in (("name", name), ("email", email)) if v}
        if only_them:
            body["onlyThem"] = True
        link = api.call("POST", f"/artifacts/{file.get('artifactId') or file['id']}/links", body)
        yield from link_messages(self, link, f"Made a link for {quoted(name or email)} to")
