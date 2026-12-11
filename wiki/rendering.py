"""Markdown body and infobox rendering.

Markdown is rendered with markdown-it-py (CommonMark), keeping single line breaks the way
Discord does, and the HTML is then sanitized with nh3 so pasted HTML or scripts can never
break the page or attack readers.
"""

import re
from dataclasses import dataclass, field

import nh3
from django.utils.text import slugify
from markdown_it import MarkdownIt

# CommonMark, with single line breaks kept as <br>. Raw HTML passes through the parser and
# is then cleaned by nh3, so harmless tags survive and dangerous ones are removed.
_md = MarkdownIt("commonmark", {"breaks": True, "html": True})


@dataclass
class RenderedBody:
    html: str
    toc: list = field(default_factory=list)


_HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
# nh3's safe defaults, plus an id on headings so the contents box can link to them.
_ATTRIBUTES = {
    **nh3.ALLOWED_ATTRIBUTES,
    **{tag: nh3.ALLOWED_ATTRIBUTES.get(tag, set()) | {"id"} for tag in _HEADINGS},
}


def _sanitize(html):
    return nh3.clean(html, attributes=_ATTRIBUTES, link_rel="noopener noreferrer")


def _plain_text(inline_token):
    """The visible text of a heading, without Markdown formatting."""
    return "".join(
        child.content
        for child in inline_token.children or []
        if child.type in ("text", "code_inline")
    ).strip()


def render_body(text):
    """Render an entry's Markdown body to safe HTML, with a table of contents.

    Every heading gets an id made from its text (repeats get -1, -2, ...), and the
    contents list holds {"level", "text", "id"} for each heading, in order.
    """
    tokens = _md.parse(text or "")
    toc, used = [], set()
    for i, token in enumerate(tokens):
        if token.type != "heading_open":
            continue
        title = _plain_text(tokens[i + 1])
        base = slugify(title) or "section"
        anchor, n = base, 1
        while anchor in used:
            anchor = f"{base}-{n}"
            n += 1
        used.add(anchor)
        token.attrSet("id", anchor)
        toc.append({"level": int(token.tag[1]), "text": title, "id": anchor})
    html = _md.renderer.render(tokens, _md.options, {})
    return RenderedBody(html=_sanitize(html), toc=toc)


# "Label: value". The label is the text before the first colon that is followed by a
# space or the end of the line, so a colon inside a URL (https://...) does not count.
_LABEL_LINE = re.compile(r"^([^:]+?):(?:\s+(.*))?$")


def _render_inline(text):
    """Render one line of inline Markdown (links, bold, ...) to safe HTML."""
    return _sanitize(_md.renderInline(text)).strip()


def parse_infobox(text):
    """Turn infobox text into rows for the sidebar table.

    Returns, in order, {"label", "value"} rows and {"note"} rows (lines with no label,
    shown full width). Values and notes are inline Markdown rendered to safe HTML; labels
    are plain text for the template to escape. Blank lines and labels with no value (for
    example a suggested label left empty) are skipped.
    """
    rows = []
    for line in (text or "").splitlines():
        line = line.strip()
        if not line:
            continue
        match = _LABEL_LINE.match(line)
        if match:
            label, value = match.group(1).strip(), (match.group(2) or "").strip()
            if value:
                rows.append({"label": label, "value": _render_inline(value)})
        else:
            rows.append({"note": _render_inline(line)})
    return rows
