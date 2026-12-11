"""Markdown body and infobox rendering. Pure functions: no database needed."""

from wiki.rendering import parse_infobox, render_body


def test_body_renders_markdown_keeps_line_breaks_and_strips_unsafe_html():
    text = (
        "She mapped the **Shifting Coast**.\n"
        "Then she vanished.\n"
        "\n"
        "See [the Coast](/entries/2/shifting-coast/).\n"
        "<script>alert('x')</script>\n"
        '<a href="javascript:alert(1)" onclick="evil()">bad link</a>'
    )

    html = render_body(text).html

    assert "<strong>Shifting Coast</strong>" in html
    # A single line break is kept, Discord-style.
    assert "Coast</strong>.<br" in html and "Then she vanished." in html
    assert '<a href="/entries/2/shifting-coast/"' in html
    assert "<script" not in html
    assert "javascript:" not in html
    assert "onclick" not in html


def test_headings_get_anchor_ids_and_build_the_table_of_contents():
    text = "Intro text.\n\n## Early Life\n\nBorn at sea.\n\n### The *Storm*\n\n## Early Life\n"

    rendered = render_body(text)

    # Each heading keeps an id after sanitizing; repeated headings get distinct ids.
    assert '<h2 id="early-life">Early Life</h2>' in rendered.html
    assert '<h3 id="the-storm">The <em>Storm</em></h3>' in rendered.html
    assert '<h2 id="early-life-1">Early Life</h2>' in rendered.html
    # The contents list points at those ids, in order, with plain-text titles.
    assert rendered.toc == [
        {"level": 2, "text": "Early Life", "id": "early-life"},
        {"level": 3, "text": "The Storm", "id": "the-storm"},
        {"level": 2, "text": "Early Life", "id": "early-life-1"},
    ]


def test_infobox_lines_become_label_rows_and_notes():
    text = (
        "Species: Half-elf\n"
        "\n"
        "   \n"
        "Home: [Shifting Coast](/entries/2/shifting-coast/)\n"
        "Motto: Map it: then sail it\n"
        "Age:\n"
        "Once *exiled* from court\n"
        "https://example.com/maps\n"
        "Weakness: <script>alert(1)</script>salt\n"
    )

    rows = parse_infobox(text)

    assert rows == [
        {"label": "Species", "value": "Half-elf"},
        {
            "label": "Home",
            "value": '<a href="/entries/2/shifting-coast/" rel="noopener noreferrer">'
            "Shifting Coast</a>",
        },
        # Only the first colon separates the label; later ones belong to the value.
        {"label": "Motto", "value": "Map it: then sail it"},
        # "Age:" was left empty (e.g. a pre-filled label), so it is hidden.
        # Lines without a label are full-width notes, also inline Markdown.
        {"note": "Once <em>exiled</em> from court"},
        # A colon with no space after it (as in a URL) does not make a label.
        {"note": "https://example.com/maps"},
        {"label": "Weakness", "value": "salt"},
    ]
