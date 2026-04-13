from __future__ import annotations

import html
import re
import sys
from pathlib import Path

import markdown


MERMAID_RE = re.compile(r"```mermaid\s*\n(.*?)```", re.DOTALL)
WINDOWS_LINK_RE = re.compile(r"\[([^\]]+)\]\(([A-Za-z]:\\[^)]+)\)")


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{title}</title>
  <style>
    :root {{
      --text: #102033;
      --muted: #5b6b79;
      --border: #d8e0e7;
      --accent: #0f5db8;
      --bg: #ffffff;
      --soft: #f6f8fb;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Microsoft YaHei", "PingFang SC", "Noto Sans SC", Arial, sans-serif;
      color: var(--text);
      background: var(--bg);
      line-height: 1.72;
    }}
    main {{
      max-width: 900px;
      margin: 0 auto;
      padding: 32px 36px 64px;
    }}
    h1, h2, h3, h4 {{
      color: #0b1f33;
      line-height: 1.3;
      page-break-after: avoid;
    }}
    h1 {{
      font-size: 30px;
      margin: 0 0 20px;
      padding-bottom: 14px;
      border-bottom: 2px solid var(--accent);
    }}
    h2 {{
      margin-top: 34px;
      font-size: 22px;
      border-left: 4px solid var(--accent);
      padding-left: 10px;
    }}
    h3 {{
      margin-top: 24px;
      font-size: 18px;
    }}
    p, li {{
      font-size: 14px;
    }}
    ul, ol {{
      padding-left: 24px;
    }}
    code {{
      background: #eef4fb;
      color: #0b407d;
      padding: 2px 5px;
      border-radius: 4px;
      font-size: 0.95em;
    }}
    pre {{
      background: #0f1720;
      color: #e8eef6;
      padding: 14px 16px;
      border-radius: 8px;
      overflow-x: auto;
      white-space: pre-wrap;
      word-break: break-word;
    }}
    a {{
      color: var(--accent);
      text-decoration: none;
    }}
    blockquote {{
      margin: 16px 0;
      padding: 10px 14px;
      background: var(--soft);
      border-left: 4px solid var(--accent);
      color: var(--muted);
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 16px 0;
    }}
    th, td {{
      border: 1px solid var(--border);
      padding: 10px 12px;
      text-align: left;
      vertical-align: top;
      font-size: 14px;
    }}
    th {{
      background: var(--soft);
    }}
    .doc-meta {{
      margin: 0 0 24px;
      color: var(--muted);
      font-size: 13px;
    }}
    .mermaid {{
      margin: 18px 0 24px;
      padding: 12px;
      background: #fff;
      border: 1px solid var(--border);
      border-radius: 10px;
      display: flex;
      justify-content: center;
      page-break-inside: avoid;
    }}
    .mermaid svg {{
      max-width: 100%;
      height: auto;
    }}
    .page-break {{
      page-break-before: always;
    }}
    @page {{
      size: A4;
      margin: 16mm 12mm 18mm;
    }}
  </style>
</head>
<body>
  <main>
    <div class="doc-meta">Generated from Markdown PRD</div>
    {content}
  </main>
  <script src="https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"></script>
  <script>
    async function renderMermaid() {{
      const blocks = document.querySelectorAll(".mermaid");
      if (!blocks.length) {{
        window.__PDF_READY = true;
        return;
      }}
      mermaid.initialize({{ startOnLoad: false, theme: "default", securityLevel: "loose" }});
      await mermaid.run({{ nodes: blocks }});
      window.__PDF_READY = true;
    }}

    window.__PDF_READY = false;
    window.addEventListener("load", () => {{
      renderMermaid().catch((error) => {{
        console.error(error);
        window.__PDF_READY = true;
      }});
    }});
  </script>
</body>
</html>
"""


def normalize_local_links(text: str) -> str:
    def replace(match: re.Match[str]) -> str:
        label = match.group(1)
        raw_path = match.group(2)
        posix_path = raw_path.replace("\\", "/")
        return f"[{label}](file:///{posix_path})"

    return WINDOWS_LINK_RE.sub(replace, text)


def markdown_to_html(text: str) -> str:
    mermaid_blocks: list[str] = []

    def stash_mermaid(match: re.Match[str]) -> str:
        mermaid_blocks.append(match.group(1).strip())
        return f"MERMAID_PLACEHOLDER_{len(mermaid_blocks) - 1}"

    normalized = normalize_local_links(text)
    without_mermaid = MERMAID_RE.sub(stash_mermaid, normalized)
    rendered = markdown.markdown(
        without_mermaid,
        extensions=["fenced_code", "tables", "sane_lists", "nl2br"],
        output_format="html5",
    )

    for index, block in enumerate(mermaid_blocks):
        placeholder = f"<p>MERMAID_PLACEHOLDER_{index}</p>"
        mermaid_html = f'<div class="mermaid">{html.escape(block)}</div>'
        rendered = rendered.replace(placeholder, mermaid_html)

    return rendered


def main() -> int:
    if len(sys.argv) != 3:
        print("Usage: python tools/render_markdown_to_html.py <input.md> <output.html>")
        return 1

    input_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2])

    markdown_text = input_path.read_text(encoding="utf-8")
    html_body = markdown_to_html(markdown_text)
    title = input_path.stem
    document = HTML_TEMPLATE.format(title=html.escape(title), content=html_body)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(document, encoding="utf-8")
    print(f"HTML written to {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
