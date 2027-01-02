#!/usr/bin/env python3
"""Generate the FREAK V3 documentation site.

Reads content/*.md (a small, fixed Markdown subset), injects verified examples
from examples/verified.json, and writes a dependency-free static site into
site/. The output works straight from the filesystem -- no server, no CDN.

Usage:
    python tools/build_docs.py
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evidence import uses_v4, validate, validate_v4

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
SITE = ROOT / "site"
ASSETS = SITE / "assets"
VERIFIED = ROOT / "examples" / "verified.json"
V4_VERIFIED = ROOT / "examples-v4" / "verified.json"

# Sidebar order and grouping. Every entry is a content/<slug>.md file.
NAV = [
    ("The Freak Book", [
        ("book", "Contents"),
        ("book-introduction", "Introduction"),
        ("book-getting-started", "1 · Getting started"),
        ("book-guessing-game", "2 · A guessing game"),
        ("book-pilots-and-types", "3 · Pilots, values and types"),
        ("book-tasks", "4 · Tasks"),
        ("book-control-flow", "5 · Control flow"),
        ("book-words", "6 · Words"),
        ("book-shapes", "7 · Shapes"),
        ("book-methods", "8 · Methods and impl"),
        ("book-lists", "9 · Lists"),
        ("book-handling-failure", "14 · Handling failure"),
        ("book-program-structure", "15 · Program structure"),
    ]),
    ("Start here", [
        ("index", "Overview"),
        ("getting-started", "Build from source"),
        ("cli", "Compiler CLI"),
        ("hangar", "Hangar & packages"),
    ]),
    ("Tutorials", [
        ("tutorial-first-program", "1 · Your first program"),
        ("tutorial-cli-tool", "2 · A command-line tool"),
        ("tutorial-data", "3 · Modelling data"),
    ]),
    ("Language", [
        ("language-basics", "Bindings & types"),
        ("tasks", "Tasks"),
        ("control-flow", "Control flow"),
        ("operators", "Operators"),
        ("words", "Words & interpolation"),
        ("shapes", "Shapes & impl"),
        ("arrays", "Lists & arrays"),
        ("console", "Coloured output"),
        ("anime-layer", "Anime layer"),
        ("ffi", "extern & FFI"),
        ("shared-libraries", "Shared libraries & C#"),
    ]),
    ("Reference", [
        ("stdlib", "Standard library"),
        ("grammar", "Grammar"),
        ("conformance", "Bible vs V3"),
        ("not-in-v3", "Not in V3"),
        ("examples", "Verified examples"),
    ]),
]

KEYWORDS = {
    "pilot", "fixed", "task", "say", "shape", "impl", "doctrine", "launch",
    "use", "as", "in", "lend", "mut", "move", "copy", "break", "continue",
    "if", "else", "when", "repeat", "times", "until", "done", "for", "each",
    "check", "result", "got", "nobody", "some", "ok", "err", "sessions",
    "max", "foreshadow", "payoff", "route", "sadly", "deus_ex_machina",
    "isekai", "eventually", "and", "or", "not", "nakama", "tsundere",
    "extern", "give back", "or else", "trust me", "for each", "for science",
    "training arc", "bringing back", "only on", "while", "grounded pilot",
}
PAGE_LINK_RE = re.compile(r'href="([a-z0-9-]+)\.html')

LITERALS = {"true", "false", "yes", "no", "hai", "iie"}
MULTIWORD = ["give back", "or else", "trust me", "for each", "for science",
             "training arc", "bringing back", "only on", "PLUS ULTRA",
             "FINAL FORM"]


# --------------------------------------------------------------------------
# FREAK syntax highlighting
# --------------------------------------------------------------------------

V4_TYPES = {"uint", "tiny", "float", "float32", "char", "big"}


def highlight_fk(code: str, v4: bool = False) -> str:
    """Tokenise FREAK source into <span> runs. Operates on raw text.

    V3 reserves its keywords in every letter case, so the default colours
    `Max` like `max`. V4 matches keywords by exact lowercase spelling; with
    v4=True a capitalised keyword is coloured as the ordinary name it is.
    """
    out = []
    i = 0
    n = len(code)
    while i < n:
        ch = code[i]

        # line comment
        if ch == "-" and i + 1 < n and code[i + 1] == "-":
            j = code.find("\n", i)
            j = n if j == -1 else j
            out.append(f'<span class="c-com">{html.escape(code[i:j])}</span>')
            i = j
            continue

        # string literal, with {interpolation} highlighted inside
        if ch == '"':
            j = i + 1
            while j < n:
                if code[j] == "\\":
                    j += 2
                    continue
                if code[j] == '"':
                    j += 1
                    break
                j += 1
            raw = code[i:j]
            esc = html.escape(raw)
            esc = re.sub(r"\{([A-Za-z_][A-Za-z0-9_.]*)\}",
                         r'<span class="c-interp">{\1}</span>', esc)
            out.append(f'<span class="c-str">{esc}</span>')
            i = j
            continue

        # number
        if ch.isdigit():
            j = i
            while j < n and (code[j].isdigit() or code[j] == "."):
                j += 1
            out.append(f'<span class="c-num">{html.escape(code[i:j])}</span>')
            i = j
            continue

        # identifier / keyword (including multi-word keywords)
        if ch.isalpha() or ch == "_":
            j = i
            while j < n and (code[j].isalnum() or code[j] == "_"):
                j += 1
            word = code[i:j]

            matched = None
            for phrase in MULTIWORD:
                head = phrase.split()[0]
                if word.lower() == head.lower():
                    look = code[i:i + len(phrase) + 4]
                    m = re.match(r"(\w+)(\s+)(\w+)", look)
                    if m and f"{m.group(1)} {m.group(3)}".lower() == phrase.lower():
                        matched = i + len(m.group(0))
                        break
            if matched:
                out.append(f'<span class="c-kw">{html.escape(code[i:matched])}</span>')
                i = matched
                continue

            low = word.lower()
            if low in LITERALS:
                cls = "c-lit"
            elif (word if v4 else low) in KEYWORDS:
                cls = "c-kw"
            elif word in ("int", "num", "word", "bool", "void", "self") or (v4 and word in V4_TYPES):
                cls = "c-type"
            elif v4 and low in KEYWORDS:
                cls = ""
            elif j < n and code[j] == "(":
                cls = "c-fn"
            elif word[:1].isupper():
                cls = "c-type"
            else:
                cls = ""
            token = html.escape(word)
            out.append(f'<span class="{cls}">{token}</span>' if cls else token)
            i = j
            continue

        # annotation
        if ch == "@":
            j = i + 1
            while j < n and (code[j].isalnum() or code[j] == "_"):
                j += 1
            out.append(f'<span class="c-attr">{html.escape(code[i:j])}</span>')
            i = j
            continue

        if ch in "+-*/%<>=!|?:&":
            j = i
            while j < n and code[j] in "+-*/%<>=!|?:&":
                j += 1
            out.append(f'<span class="c-op">{html.escape(code[i:j])}</span>')
            i = j
            continue

        out.append(html.escape(ch))
        i += 1

    return "".join(out)


# --------------------------------------------------------------------------
# Terminal output rendering lives in ansi_html.py
# --------------------------------------------------------------------------

from ansi_html import render as ansi_to_html, has_ansi   # noqa: E402
from status_pills import expand as expand_status_pills   # noqa: E402


# --------------------------------------------------------------------------
# Inline markdown
# --------------------------------------------------------------------------

def split_row(row: str) -> list[str]:
    """Split a table row on cell boundaries only.

    A '|' is a boundary unless it is backslash-escaped or sits inside a
    `code span`, so rows may talk about the pipe operator without contortions.
    """
    guard = "\x00PIPE\x00"
    protected = re.sub(r"`[^`]*`",
                       lambda m: m.group(0).replace("|", guard), row)
    cells = re.split(r"(?<!\\)\|", protected.strip().strip("|"))
    return [c.replace(guard, "|").strip() for c in cells]


def unquote_line(line: str) -> str:
    """Drop a blockquote marker and the space that usually follows it."""
    text = line.strip()
    if text.startswith(">"):
        text = text[1:]
        if text.startswith(" "):
            text = text[1:]
        else:
            text = text.lstrip()
    return text.rstrip()


def render_callout_body(quoted: list[str]) -> tuple[str, list[str]]:
    """Render a callout as paragraphs, keeping fenced blocks as code."""
    parts: list[str] = []
    search: list[str] = []
    para: list[str] = []
    i = 0
    n = len(quoted)

    def flush() -> None:
        nonlocal para
        text = " ".join(x for x in para if x)
        para = []
        if text:
            search.append(text)
            parts.append(f"<p>{inline(text)}</p>")

    while i < n:
        stripped = quoted[i].strip()
        if stripped.startswith("```"):
            flush()
            lang = stripped[3:].strip() or "text"
            i += 1
            block = []
            while i < n and not quoted[i].strip().startswith("```"):
                block.append(quoted[i])
                i += 1
            if i < n:
                i += 1
            code = "\n".join(block)
            search.append(code)
            rendered = highlight_fk(code) if lang == "fk" else html.escape(code)
            parts.append(f'<pre class="code"><code>{rendered}</code></pre>')
            continue
        para.append(stripped)
        i += 1
    flush()
    return "".join(parts), search


def inline(text: str) -> str:
    """`code`, **bold**, *italic*, [label](href) -- escaping everything else."""
    text = text.replace("\\|", "|")
    # Code spans are set aside first, so that **bold** and *italic* may
    # contain them, as in **`-> int` is optional.**
    codes: list[str] = []

    def stash(match: re.Match) -> str:
        codes.append(f"<code>{html.escape(match.group(0)[1:-1])}</code>")
        return f"\x00{len(codes) - 1}\x00"

    seg = html.escape(re.sub(r"`[^`]+`", stash, text))
    seg = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', seg)
    seg = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", seg)
    seg = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"<em>\1</em>", seg)
    seg = re.sub(r"\x00(\d+)\x00", lambda match: codes[int(match.group(1))], seg)
    return expand_status_pills(seg)


def slugify(text: str) -> str:
    s = re.sub(r"[^\w\s-]", "", text.lower()).strip()
    return re.sub(r"[\s_]+", "-", s) or "section"


# --------------------------------------------------------------------------
# Example cards
# --------------------------------------------------------------------------

def listing_html(row: dict, folder: str) -> list[str]:
    """The program's code: one block, or one block per file of a project."""
    files = row.get("files")
    if not files:
        return [f'  <pre class="code"><code>{highlight_fk(row["source"].rstrip())}</code></pre>']
    out = []
    for path, text in files.items():
        code = highlight_fk(text.rstrip()) if path.endswith(".fk") else html.escape(text.rstrip())
        out.append(f'  <div class="ex-file">{html.escape(folder + row["file"] + path)}</div>')
        out.append(f'  <pre class="code"><code>{code}</code></pre>')
    return out


def example_card(name: str, data: dict, mode: str = "full") -> str:
    ex = data["examples"].get(name)
    if ex is None:
        return f'<div class="callout warn"><p>Missing example: {html.escape(name)}</p></div>'

    ok = ex["compiled"]
    badge = ('<span class="badge ok">compiles</span>' if ok
             else '<span class="badge bad">does not compile</span>')
    ran = ex.get("ran")
    if ok and ran:
        badge += '<span class="badge ok">runs</span>'
    if ex.get("compiler_line"):
        badge += '<span class="badge flag">--v3.5</span>'
    if ex.get("strict_borrow") is False:
        badge += '<span class="badge flag">default mode only</span>'

    body = [
        '<figure class="example">',
        '  <figcaption>',
        f'    <span class="ex-name">examples/{html.escape(ex["file"])}</span>',
        f'    <span class="ex-badges">{badge}</span>',
        '  </figcaption>',
        *listing_html(ex, "examples/"),
    ]

    if mode == "full" and (ex.get("args") or ex.get("stdin")):
        if ex.get("args"):
            shown = " ".join(ex["args"])
            body.append('  <div class="ex-out">')
            body.append('    <div class="ex-out-head">Run with arguments</div>')
            body.append(f'    <pre class="stdout"><code>{html.escape(shown)}</code></pre>')
            body.append('  </div>')
        if ex.get("stdin"):
            body.append('  <div class="ex-out">')
            body.append('    <div class="ex-out-head">Typed at the prompts</div>')
            body.append(f'    <pre class="stdout"><code>{html.escape(ex["stdin"].rstrip())}</code></pre>')
            body.append('  </div>')

    if mode == "full" and ex.get("stdout"):
        raw = ex["stdout"]
        coloured = has_ansi(raw)
        label = "Program output (ANSI rendered)" if coloured else "Program output"
        rendered = ansi_to_html(raw) if coloured else html.escape(raw)
        cls = "stdout term" if coloured else "stdout"
        body.append('  <div class="ex-out">')
        body.append(f'    <div class="ex-out-head">{label}</div>')
        body.append(f'    <pre class="{cls}"><code>{rendered}</code></pre>')
        body.append('  </div>')

    if mode == "full" and ex.get("exit_code"):
        body.append('  <div class="ex-out">')
        body.append(f'    <div class="ex-out-head">Exit code {int(ex["exit_code"])}</div>')
        body.append('  </div>')

    if not ok and ex.get("errors"):
        errs = "\n".join(ex["errors"])
        body.append(f'  <pre class="stdout err"><code>{html.escape(errs)}</code></pre>')

    body.append("</figure>")
    return "\n".join(body)


def diagnostic_card(name: str, data: dict) -> str:
    """A program the V3 release rejects, with the diagnostic it really printed."""
    row = data.get("diagnostics", {}).get(name)
    if row is None:
        return f'<div class="callout warn"><p>Missing diagnostic: {html.escape(name)}</p></div>'
    flags = " ".join(["--v3.5", *row.get("flags", [])])
    badge = '<span class="badge bad">does not compile</span>'
    if flags:
        badge += f'<span class="badge flag">{html.escape(flags)}</span>'
    return "\n".join([
        '<figure class="example">',
        '  <figcaption>',
        f'    <span class="ex-name">diagnostics/v3/{html.escape(row["file"])}</span>',
        f'    <span class="ex-badges">{badge}</span>',
        '  </figcaption>',
        *listing_html(row, "diagnostics/v3/"),
        '  <div class="ex-out">',
        '    <div class="ex-out-head">Compiler diagnostic</div>',
        f'    <pre class="stdout err"><code>{html.escape(row["message"])}</code></pre>',
        '  </div>',
        '</figure>',
    ])


def v4_card(name: str, v4: dict | None) -> str:
    """A program checked against the pinned V4 development snapshot."""
    row = (v4 or {}).get("examples", {}).get(name)
    if row is None:
        return f'<div class="callout warn"><p>Missing V4 example: {html.escape(name)}</p></div>'
    snap = v4["snapshot"]
    if snap.get("release"):
        label = f'V4 in {snap["release"]} · {snap["commit"][:10]}'
    else:
        label = f'V4 snapshot {snap["commit"][:10]}'
    badge = f'<span class="badge v4">{html.escape(label)}</span>'
    if row["built"]:
        badge += '<span class="badge ok">runs</span>'
    else:
        badge += '<span class="badge bad">rejected</span>'
    body = [
        '<figure class="example v4">',
        '  <figcaption>',
        f'    <span class="ex-name">examples-v4/{html.escape(row["file"])}</span>',
        f'    <span class="ex-badges">{badge}</span>',
        '  </figcaption>',
        f'  <pre class="code"><code>{highlight_fk(row["source"].rstrip(), v4=True)}</code></pre>',
    ]
    if row["built"]:
        if row.get("stdout"):
            body.append('  <div class="ex-out">')
            body.append('    <div class="ex-out-head">Program output</div>')
            body.append(f'    <pre class="stdout"><code>{html.escape(row["stdout"])}</code></pre>')
            body.append('  </div>')
        if row.get("exit_code"):
            body.append('  <div class="ex-out">')
            body.append(f'    <div class="ex-out-head">Exit code {int(row["exit_code"])}</div>')
            body.append('  </div>')
    else:
        body.append('  <div class="ex-out">')
        body.append('    <div class="ex-out-head">V4 diagnostic</div>')
        body.append(f'    <pre class="stdout err"><code>{html.escape(row.get("diagnostic", ""))}</code></pre>')
        body.append('  </div>')
    body.append("</figure>")
    return "\n".join(body)


# --------------------------------------------------------------------------
# Block markdown
# --------------------------------------------------------------------------

# Markdown name -> (CSS class, title). "v4" is the reference pages' "this is
# specified but V3 lacks it"; the book adds "maverick" for behaviour checked on
# the pinned V4 snapshot and "planned" for bible features no compiler runs yet.
CALLOUT_KINDS = {
    "note": ("note", "Note"),
    "warn": ("warn", "Careful"),
    "v4": ("v4", "Not in V3"),
    "tip": ("tip", "Tip"),
    "maverick": ("v4", "In V4"),
    "planned": ("planned", "Planned"),
}


def render_blocks(lines: list[str], data: dict, headings: list, search_rows: list,
                  page_slug: str, page_title: str, v4: dict | None = None) -> str:
    out = []
    i = 0
    n = len(lines)

    def push_search(anchor, heading, text):
        """Index a section as one or more ~700-character chunks.

        Chunking rather than truncating means a term late in a long section is
        still findable, while each snippet stays tight enough to be readable.
        """
        text = re.sub(r"\s+", " ", text).strip()
        if not text:
            return
        limit = 700
        words = text.split(" ")
        chunk: list[str] = []
        size = 0
        chunks: list[str] = []
        for w in words:
            if size + len(w) + 1 > limit and chunk:
                chunks.append(" ".join(chunk))
                chunk, size = [], 0
            chunk.append(w)
            size += len(w) + 1
        if chunk:
            chunks.append(" ".join(chunk))
        for part in chunks:
            search_rows.append({
                "p": page_slug, "t": page_title,
                "a": anchor, "h": heading, "x": part,
            })

    current_anchor = ""
    current_heading = page_title
    buffer_text = []

    def flush_search():
        nonlocal buffer_text
        if buffer_text:
            push_search(current_anchor, current_heading, " ".join(buffer_text))
            buffer_text = []

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # directives
        m = re.fullmatch(r"\{\{example:([\w-]+)(\|source)?\}\}", stripped)
        if m:
            out.append(example_card(m.group(1), data,
                                    "source" if m.group(2) else "full"))
            ex = data["examples"].get(m.group(1))
            if ex:
                buffer_text.append(ex["source"])
            i += 1
            continue

        m = re.fullmatch(r"\{\{diagnostic:([\w-]+)\}\}", stripped)
        if m:
            out.append(diagnostic_card(m.group(1), data))
            row = data.get("diagnostics", {}).get(m.group(1))
            if row:
                buffer_text.append(row["source"] + " " + row["message"])
            i += 1
            continue

        m = re.fullmatch(r"\{\{v4:([\w-]+)\}\}", stripped)
        if m:
            out.append(v4_card(m.group(1), v4))
            row = (v4 or {}).get("examples", {}).get(m.group(1))
            if row:
                buffer_text.append(row["source"])
            i += 1
            continue

        if stripped == "{{v4-snapshot}}":
            if v4:
                snap = v4["snapshot"]
                if snap.get("release"):
                    title_text = f'V4 notes match V4 in FREAK {snap["release"]}'
                    detail = (f'Checked with V4 from the {html.escape(snap["release"])} release, '
                              f'built from Freak-lang commit <code>{html.escape(snap["commit"][:10])}</code> '
                              f'({html.escape(snap["commit_date"][:10])}), on {html.escape(v4["generated_utc"])}. '
                              'V4 is the default compiler since v0.17.0; these notes describe that release and nothing newer.')
                else:
                    title_text = 'V4 notes match the pinned development snapshot'
                    detail = (f'Checked against Freak-lang commit <code>{html.escape(snap["commit"][:10])}</code> '
                              f'({html.escape(snap["commit_date"][:10])}) on {html.escape(v4["generated_utc"])}. '
                              'V4 has no release; these notes describe that one commit and nothing newer.')
                out.append(
                    '<div class="summary-card v4">'
                    f'<div class="sc-num">{v4["passed"]}/{v4["total"]}</div>'
                    f'<div class="sc-body"><strong>{html.escape(title_text)}</strong>'
                    f'<span>{detail}</span></div></div>'
                )
            i += 1
            continue

        if stripped == "{{verified-summary}}":
            out.append(
                '<div class="summary-card">'
                f'<div class="sc-num">{data["compiled"]}/{data["total"]}</div>'
                '<div class="sc-body"><strong>executable examples compile and pass</strong>'
                f'<span>Verified with {html.escape(data["compiler"])} on '
                f'{html.escape(data["generated_utc"])}. Every code block on this '
                'site marked <em>compiles</em> was built, executed, and checked '
                'against its reviewed expected output.</span></div></div>'
            )
            i += 1
            continue

        # headings
        if stripped.startswith("#"):
            level = len(stripped) - len(stripped.lstrip("#"))
            text = stripped[level:].strip()
            anchor = slugify(text)
            flush_search()
            current_anchor = anchor
            current_heading = text
            if level <= 3:
                headings.append({"level": level, "text": text, "anchor": anchor})
            out.append(
                f'<h{level} id="{anchor}">{inline(text)}'
                f'<a class="anchor" href="#{anchor}" aria-label="Link to this section">#</a>'
                f"</h{level}>"
            )
            i += 1
            continue

        # fenced code
        if stripped.startswith("```"):
            lang = stripped[3:].strip() or "text"
            i += 1
            block = []
            while i < n and not lines[i].strip().startswith("```"):
                block.append(lines[i])
                i += 1
            i += 1
            code = "\n".join(block)
            buffer_text.append(code)
            rendered = highlight_fk(code) if lang == "fk" else html.escape(code)
            label = {"fk": "FREAK", "sh": "shell", "text": "", "toml": "TOML", "csharp": "C#", "xml": "XML"}.get(lang, lang)
            tag = f'<span class="code-lang">{label}</span>' if label else ""
            if lang == 'fk':
                out.append('<p class="snippet-note"><small>Illustrative snippet; not independently verified. '
                           'Use the badged executable examples for tested programs.</small></p>')
            out.append(f'<div class="codeblock">{tag}'
                       f'<pre class="code"><code>{rendered}</code></pre></div>')
            continue

        # callout
        m = re.match(r">\s*\[!(\w+)\]\s*(.*)", stripped)
        if m and m.group(1).lower() in CALLOUT_KINDS:
            kind, callout_title = CALLOUT_KINDS[m.group(1).lower()]
            quoted = []
            if m.group(2).strip():
                quoted.append(m.group(2).strip())
            i += 1
            while i < n and lines[i].strip().startswith(">"):
                quoted.append(unquote_line(lines[i]))
                i += 1
            inner, search_bits = render_callout_body(quoted)
            buffer_text.extend(search_bits)
            out.append(f'<div class="callout {kind}">'
                       f'<div class="callout-title">{callout_title}</div>'
                       f"{inner}</div>")
            continue

        # Page lede: a "> ..." line that is not a callout. Markdown calls it a
        # blockquote; here it is the one-line summary under the title, so it
        # renders as a lede paragraph rather than keeping the marker.
        if stripped.startswith(">") and not stripped.startswith("> [!"):
            quoted = []
            while i < n and lines[i].strip().startswith(">"):
                quoted.append(lines[i].strip().lstrip(">").strip())
                i += 1
            text = " ".join(x for x in quoted if x)
            buffer_text.append(text)
            out.append(f'<p class="lede">{inline(text)}</p>')
            continue

        # table
        if stripped.startswith("|"):
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append(lines[i].strip())
                i += 1
            if len(rows) >= 2 and set(rows[1].replace("|", "").strip()) <= set("-: "):
                head = split_row(rows[0])
                body_rows = [split_row(r) for r in rows[2:]]
                buffer_text.append(" ".join(head))
                for r in body_rows:
                    buffer_text.append(" ".join(r))
                thead = "".join(f"<th>{inline(c)}</th>" for c in head)
                tbody = "".join(
                    "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>"
                    for r in body_rows
                )
                out.append('<div class="tablewrap"><table>'
                           f"<thead><tr>{thead}</tr></thead>"
                           f"<tbody>{tbody}</tbody></table></div>")
                continue
            for r in rows:
                out.append(f"<p>{inline(r)}</p>")
            continue

        # lists
        if re.match(r"[-*]\s+", stripped) or re.match(r"\d+\.\s+", stripped):
            ordered = bool(re.match(r"\d+\.\s+", stripped))
            items = []
            while i < n:
                s = lines[i].strip()
                if not s:
                    break
                m2 = re.match(r"(?:[-*]|\d+\.)\s+(.*)", s)
                if not m2:
                    if items:
                        items[-1] += " " + s
                        i += 1
                        continue
                    break
                items.append(m2.group(1))
                i += 1
            buffer_text.extend(items)
            tag = "ol" if ordered else "ul"
            body = "".join(f"<li>{inline(x)}</li>" for x in items)
            out.append(f"<{tag}>{body}</{tag}>")
            continue

        # paragraph
        para = [stripped]
        i += 1
        while i < n and lines[i].strip() and not re.match(
                r"^(#|```|\||[-*]\s|\d+\.\s|>|\{\{)", lines[i].strip()):
            para.append(lines[i].strip())
            i += 1
        text = " ".join(para)
        buffer_text.append(text)
        out.append(f"<p>{inline(text)}</p>")

    flush_search()
    return "\n".join(out)


# --------------------------------------------------------------------------
# Page shell
# --------------------------------------------------------------------------

def sidebar_html(active: str) -> str:
    parts = ['<nav class="sidebar-nav">']
    for group, items in NAV:
        parts.append(f'<div class="nav-group"><div class="nav-group-title">{group}</div><ul>')
        for slug, label in items:
            cls = ' class="active"' if slug == active else ""
            parts.append(f'<li><a href="{slug}.html"{cls}>{label}</a></li>')
        parts.append("</ul></div>")
    parts.append("</nav>")
    return "\n".join(parts)


def toc_html(headings: list) -> str:
    items = [h for h in headings if h["level"] == 2]
    if len(items) < 2:
        return ""
    links = "".join(
        f'<li><a href="#{h["anchor"]}">{inline(h["text"])}</a></li>'
        for h in items
    )
    return f'<aside class="toc"><div class="toc-title">On this page</div><ul>{links}</ul></aside>'


PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} &middot; FREAK docs</title>
<meta name="description" content="{desc}">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'><stop offset='0' stop-color='%23ff64c8'/><stop offset='1' stop-color='%233cb4ff'/></linearGradient></defs><rect width='32' height='32' rx='7' fill='url(%23g)'/><path d='M11 8h11v4h-7v4h6v4h-6v8h-4z' fill='%23fff'/></svg>">
<link rel="stylesheet" href="assets/style.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="topbar">
  <button class="menu-toggle" aria-label="Toggle navigation">&#9776;</button>
  <a class="brand" href="index.html"><span class="brand-mark">FREAK</span><span class="brand-sub">docs</span></a>
  <div class="searchbox">
    <input type="search" id="q" placeholder="Search the docs&hellip;  (press /)" autocomplete="off" spellcheck="false" aria-label="Search documentation">
    <div id="results" class="results" hidden></div>
  </div>
  <span class="compiler-tag">{compiler}</span>
</header>
<div class="layout">
  <aside class="sidebar">{sidebar}</aside>
  <main id="main">
    <article class="prose">
{body}
    </article>
    <footer class="pagefoot">
      <p>Badged executable examples were compiled and run with the released <strong>{compiler}</strong>.
      {compiled}/{total} examples match their reviewed expected output. Illustrative snippets
      are labelled separately. Regenerate with <code>python tools/refresh.py</code>.</p>{v4_foot}
    </footer>
  </main>
  {toc}
</div>
<script src="assets/search-index.js"></script>
<script src="assets/app.js"></script>
</body>
</html>
"""


def validate_navigation(content: Path, nav: list) -> None:
    slugs = [slug for _, items in nav for slug, _ in items]
    if len(slugs) != len(set(slugs)):
        raise ValueError('duplicate content page in NAV')
    actual = {path.stem for path in content.glob('*.md')}
    if set(slugs) != actual:
        raise ValueError(f'NAV/content mismatch: missing files {sorted(set(slugs) - actual)}, '
                         f'unlisted pages {sorted(actual - set(slugs))}')


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fragments", metavar="DIR",
                    help="also emit body-only fragments plus manifest.json and "
                         "search-index.json into DIR, for embedding in a host site")
    args = ap.parse_args()

    data = json.loads(VERIFIED.read_text(encoding="utf-8"))
    v4 = None
    try:
        validate(data, ROOT)
        validate_navigation(CONTENT, NAV)
        if uses_v4(ROOT):
            # V4 notes are published only with their own pinned evidence.
            v4 = json.loads(V4_VERIFIED.read_text(encoding="utf-8"))
            validate_v4(v4, ROOT)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(f'Refusing to publish: {exc}', file=sys.stderr)
        return 1
    ASSETS.mkdir(parents=True, exist_ok=True)

    frag_dir = Path(args.fragments).resolve() if args.fragments else None
    if frag_dir:
        frag_dir.mkdir(parents=True, exist_ok=True)
    manifest: list[dict] = []

    search_rows: list[dict] = []
    pages = [(slug, label) for _, items in NAV for slug, label in items]

    for slug, label in pages:
        src = CONTENT / f"{slug}.md"
        if not src.exists():
            print(f"  ! missing content/{slug}.md")
            continue
        lines = src.read_text(encoding="utf-8").split("\n")

        title = label
        desc = ""
        if lines and lines[0].startswith("# "):
            title = lines[0][2:].strip()
        for ln in lines[:6]:
            if ln.startswith("> ") and not ln.startswith("> [!"):
                desc = ln[2:].strip()
                break

        headings: list = []
        body = render_blocks(lines, data, headings, search_rows, slug, title, v4)
        v4_foot = ""
        if v4:
            snap = v4["snapshot"]
            where = (f'V4 in {html.escape(snap["release"])}, built from '
                     if snap.get("release") else "the development snapshot ")
            v4_foot = (
                f"\n      <p>V4 boxes were checked against {where}"
                f'<strong>{html.escape(snap["commit"][:10])}</strong> '
                f'({html.escape(snap["commit_date"][:10])}); {v4["passed"]}/{v4["total"]} V4 examples '
                "match their reviewed expectation. Regenerate with "
                "<code>python tools/refresh.py</code>.</p>")

        page = PAGE.format(
            title=html.escape(title),
            desc=html.escape((desc or f"FREAK V3 documentation: {title}").replace("`", "")),
            sidebar=sidebar_html(slug),
            body=body,
            toc=toc_html(headings),
            compiler=html.escape(data["compiler"]),
            compiled=data["compiled"],
            total=data["total"],
            v4_foot=v4_foot,
        )
        (SITE / f"{slug}.html").write_text(page, encoding="utf-8")
        print(f"  wrote site/{slug}.html")

        if frag_dir:
            # Body-only, with in-site links rewritten for the host router.
            frag = re.sub(PAGE_LINK_RE, 'href="./\\1', body)
            (frag_dir / f"{slug}.html").write_text(frag, encoding="utf-8")
            group = next(g for g, items in NAV
                         if any(sl == slug for sl, _ in items))
            manifest.append({
                "slug": slug,
                "label": label,
                "group": group,
                "title": title,
                "description": desc,
                "headings": [h for h in headings if h["level"] == 2],
            })

    index_js = "window.SEARCH_INDEX = " + json.dumps(search_rows, separators=(",", ":")) + ";"
    (ASSETS / "search-index.js").write_text(index_js, encoding="utf-8")
    print(f"  wrote site/assets/search-index.js ({len(search_rows)} records)")

    if frag_dir:
        (frag_dir / "manifest.json").write_text(json.dumps({
            "compiler": data["compiler"],
            "generation": data["generation"],
            "channel": data["channel"],
            "provenance": data["provenance"],
            "generated_utc": data["generated_utc"],
            "examples_total": data["total"],
            "examples_compiled": data["compiled"],
            "examples_passed": data["passed"],
            "v4_snapshot": ({**v4["snapshot"], "generated_utc": v4["generated_utc"],
                             "examples_total": v4["total"], "examples_passed": v4["passed"]} if v4 else None),
            "groups": [g for g, _ in NAV],
            "pages": manifest,
        }, indent=2), encoding="utf-8")
        (frag_dir / "search-index.json").write_text(
            json.dumps(search_rows, separators=(",", ":")), encoding="utf-8")
        print(f"  wrote {len(manifest)} fragments + manifest.json + "
              f"search-index.json to {frag_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
