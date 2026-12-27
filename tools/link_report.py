from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from artifactsend.api import ArtifactSend
from artifactsend.report import build
from artifactsend.settings import whole_number


class LinkReportTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        api = ArtifactSend(self.runtime.credentials)
        report = api.on_link("GET", tool_parameters.get("link"), "/report")
        summary, data = build(report, whole_number(tool_parameters.get("max_readers"), 50, 500))
        yield self.create_text_message(summary)
        yield self.create_json_message(data)
        yield self.create_variable_message("url", data["url"] or "")
        yield self.create_variable_message("id", data["id"] or "")
        yield self.create_variable_message("title", data["title"] or "")
        yield self.create_variable_message("readers", data["readers"] or 0)
        yield self.create_variable_message("views", data["views"] or 0)
        yield self.create_variable_message("follow_up", data["followUp"])
