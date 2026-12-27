"""Text from an LLM node, ready to publish."""

import re

FENCE = re.compile(r"\s*```(markdown|md|html)[ \t]*\r?\n(.*?)\r?\n?```\s*", re.DOTALL | re.IGNORECASE)
THINKING = re.compile(r"\s*<think>.*?</think>\s*", re.DOTALL | re.IGNORECASE)


def clean(content: str, fmt: str) -> tuple[str, str]:
    """The content without what models wrap around it, and its format.

    A reasoning model may put its thinking first, and many models put a whole page in one code block. Neither is meant
    for the reader. Code blocks inside a page stay as they are.
    """
    thinking = THINKING.match(content)
    body = content[thinking.end() :] if thinking else content
    m = FENCE.fullmatch(body)
    if m:
        inner = re.search(r"^[ \t]*```(\w*)", m.group(2), re.MULTILINE)
        # A bare ``` first inside means the block closed early, and the text holds several blocks.
        if not inner or inner.group(1):
            fmt = "html" if m.group(1).lower() == "html" else "markdown"
            body = m.group(2)
    if re.match(r"\s*(<!doctype html|<html[\s>])", body, re.IGNORECASE):
        fmt = "html"
    return body.strip(), fmt
