"""What the tools that make or change a link return: text for people, JSON, and variables for the next step."""

from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from artifactsend.report import quoted
from artifactsend.settings import describe_door


def link_messages(tool: Tool, link: dict[str, Any], heading: str) -> Generator[ToolInvokeMessage, None, None]:
    title = quoted(link.get("title") or "Untitled", 120)
    yield tool.create_text_message(f"{heading} {title}\nLink: {link['url']}\n{describe_door(link)}")
    yield tool.create_json_message(link)
    for name in ("url", "id", "title"):
        yield tool.create_variable_message(name, link.get(name) or "")
