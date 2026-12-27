from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from artifactsend.api import ArtifactSend
from artifactsend.report import ago, count, quoted, who
from artifactsend.settings import text, whole_number

KEEP = ("id", "url", "title", "kind", "recipient", "access", "disabled", "views", "lastViewedAt", "createdAt")


class ListLinksTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        p = tool_parameters
        limit = whole_number(p.get("limit"), 10, 50)
        api = ArtifactSend(self.runtime.credentials)
        if text(p.get("link")):
            file = api.on_link("GET", p["link"])
            rows = api.call("GET", f"/artifacts/{file.get('artifactId') or file['id']}/links").get("data") or []
            rows.sort(key=lambda r: str(r.get("createdAt") or ""), reverse=True)
            total = len(rows)
        else:
            params = {"limit": limit, **({"query": text(p["query"])} if text(p.get("query")) else {})}
            answer = api.call("GET", "/artifacts", params=params)
            rows, total = answer.get("data") or [], answer.get("total") or 0
        links = [{k: row.get(k) for k in KEEP} for row in rows[:limit]]
        yield self.create_text_message(
            "\n".join([f"{count(total, 'link')}, newest first", *map(line, links)]) if links else "No links found."
        )
        yield self.create_json_message({"links": links, "total": total})
        yield self.create_variable_message("links", links)
        yield self.create_variable_message("total", total)


def line(link: dict[str, Any]) -> str:
    made_for = f" for {who(link['recipient'])}" if link.get("recipient") else ""
    views = link.get("views") or 0
    opened = f"opened {count(views, 'time')}, last {ago(link.get('lastViewedAt'))}" if views else "not opened yet"
    off = ", turned off" if link.get("disabled") else ""
    return f"- {quoted(link.get('title') or 'Untitled', 120)}{made_for} {link['url']} ({opened}{off})"
