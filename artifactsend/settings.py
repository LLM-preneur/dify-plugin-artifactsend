"""What people type into the tools, checked and turned into what the API takes."""

import re
from datetime import UTC, datetime, time
from typing import Any

from artifactsend.api import ArtifactSendError

MODES = {
    "email": "anyone who gives an email",
    "verified": "people who prove their email",
    "public": "anyone with the link",
}
EMAIL = re.compile(r"[^\s@,;<>]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
DOMAIN = re.compile(r"@?[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
MAX_ALLOW = 200


def text(value: Any) -> str:
    return str(value or "").strip()


def allow_list(value: Any) -> list[str]:
    """ "dana@example.com, @example.org" as a list.

    One entry that cannot be read stops everything. Skipping it could leave the link open to more people than asked.
    """
    entries = [x for x in re.split(r"[\s,;]+", text(value)) if x]
    for x in entries:
        if not (EMAIL.fullmatch(x) or DOMAIN.fullmatch(x)):
            raise ArtifactSendError(f'"{x[:80]}" is not an email or a domain such as @example.com. Nothing was shared or changed.')
    if len(entries) > MAX_ALLOW:
        raise ArtifactSendError(f"Only These People can hold up to {MAX_ALLOW} emails or domains.")
    return entries


def expiry(value: Any) -> str:
    """A date (the link closes when that day ends, UTC) or a date and time, in the future."""
    raw = text(value)
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
            at = datetime.combine(datetime.strptime(raw, "%Y-%m-%d").date(), time(23, 59, 59), UTC)
        else:
            at = datetime.fromisoformat(raw)
            at = at if at.tzinfo else at.replace(tzinfo=UTC)
        at = at.astimezone(UTC)
    except (ValueError, OverflowError):
        raise ArtifactSendError("Expires On must be a date such as 2030-01-31, or a date and time.") from None
    if at <= datetime.now(UTC):
        raise ArtifactSendError("Expires On is in the past. Pick a later date.")
    return at.isoformat().replace("+00:00", "Z")


def mode(value: Any) -> str:
    chosen = text(value)
    if chosen not in MODES:
        raise ArtifactSendError("Who Can Open It must be email, verified or public.")
    return chosen


def new_door(p: dict[str, Any]) -> dict[str, Any]:
    """Who can open a new link. A list of people always asks them to prove their email, or the list means little."""
    door: dict[str, Any] = {"mode": mode(p.get("access") or "email")}
    allow = allow_list(p.get("allow_only"))
    if allow:
        door.update(mode="verified", allow=allow)
    if text(p.get("expires_on")):
        door["expiresAt"] = expiry(p["expires_on"])
    if p.get("downloads") is not None:
        door["download"] = truthy(p["downloads"])
    return door


def truthy(value: Any) -> bool:
    return value.strip().lower() in ("true", "1", "yes", "on") if isinstance(value, str) else bool(value)


def whole_number(value: Any, default: int, most: int) -> int:
    try:
        return max(1, min(most, int(float(value))))
    except (TypeError, ValueError, OverflowError):
        return default


def describe_door(link: dict[str, Any]) -> str:
    access = link.get("access") or {}
    allow = access.get("allow") or []
    if allow:
        who = "only " + ", ".join(allow[:5]) + (f" and {len(allow) - 5} more" if len(allow) > 5 else "")
        who += ", after proving their email" if access.get("mode") == "verified" else ""
    else:
        who = MODES.get(access.get("mode", ""), "see the link's settings")
    lines = [f"Who can open it: {who}"]
    if access.get("expiresAt"):
        lines.append(f"Closes at: {access['expiresAt']}")
    if access.get("download"):
        lines.append("Downloads: on")
    if link.get("disabled"):
        lines.append("This link is turned off. Nobody can open it.")
    return "\n".join(lines)
