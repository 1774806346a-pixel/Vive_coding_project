from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


BROWSER_CANDIDATES = [
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
]


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{title}</title>
  <script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
  <style>
    @page {{
      size: A4;
      margin: 16mm 14mm 16mm 14mm;
    }}
    :root {{
      color-scheme: light;
      --fg: #18202a;
      --muted: #586174;
      --border: #d7dde6;
      --accent: #0f4c81;
      --bg-soft: #f6f8fb;
      --code-bg: #0f1720;
      --code-fg: #edf3fa;
    }}
    body {{
      margin: 0;
      font-family: "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
      color: var(--fg);
      background: white;
      line-height: 1.65;
      font-size: 14px;
    }}
    main {{
      max-width: 900px;
      margin: 0 auto;
    }}
    h1, h2, h3, h4 {{
      color: #0e2b4d;
      page-break-after: avoid;
      break-after: avoid;
    }}
    h1 {{
      font-size: 28px;
      margin: 0 0 20px;
      border-bottom: 2px solid var(--border);
      padding-bottom: 10px;
    }}
    h2 {{
      font-size: 21px;
      margin-top: 28px;
      padding-bottom: 6px;
      border-bottom: 1px solid var(--border);
    }}
    h3 {{
      font-size: 17px;
      margin-top: 22px;
    }}
    h4 {{
      font-size: 15px;
      margin-top: 18px;
    }}
    p, li {{
      widows: 3;
      orphans: 3;
    }}
    blockquote {{
      margin: 14px 0;
      padding: 8px 14px;
      border-left: 4px solid var(--accent);
      background: var(--bg-soft);
      color: var(--muted);
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 14px 0 20px;
      table-layout: fixed;
      page-break-inside: avoid;
      break-inside: avoid;
    }}
    th, td {{
      border: 1px solid var(--border);
      padding: 8px 10px;
      vertical-align: top;
      word-break: break-word;
    }}
    th {{
      background: var(--bg-soft);
      text-align: left;
    }}
    code {{
      font-family: Consolas, "Courier New", monospace;
      background: #eef3f8;
      padding: 1px 5px;
      border-radius: 4px;
      font-size: 0.94em;
    }}
    pre {{
      background: var(--code-bg);
      color: var(--code-fg);
      padding: 14px;
      border-radius: 10px;
      overflow: auto;
      page-break-inside: avoid;
      break-inside: avoid;
    }}
    pre code {{
      background: transparent;
      color: inherit;
      padding: 0;
    }}
    ul, ol {{
      padding-left: 22px;
    }}
    hr {{
      border: 0;
      border-top: 1px solid var(--border);
      margin: 24px 0;
    }}
    .mermaid {{
      margin: 18px 0 24px;
      padding: 12px;
      border: 1px solid var(--border);
      border-radius: 12px;
      background: white;
      page-break-inside: avoid;
      break-inside: avoid;
    }}
  </style>
</head>
<body>
  <main id="content"></main>
  <script id="md-source" type="text/plain">{markdown_json}</script>
  <script>
    async function render() {{
      const mdSource = JSON.parse(document.getElementById("md-source").textContent);
      marked.setOptions({{ gfm: true, breaks: false }});
      const html = marked.parse(mdSource);
      const content = document.getElementById("content");
      content.innerHTML = html;

      document.querySelectorAll("pre code.language-mermaid").forEach((block) => {{
        const pre = block.parentElement;
        const div = document.createElement("div");
        div.className = "mermaid";
        div.textContent = block.textContent;
        pre.replaceWith(div);
      }});

      mermaid.initialize({{
        startOnLoad: false,
        theme: "neutral",
        securityLevel: "loose",
        fontFamily: "Segoe UI, PingFang SC, Microsoft YaHei, sans-serif"
      }});

      const mermaidNodes = document.querySelectorAll(".mermaid");
      if (mermaidNodes.length) {{
        await mermaid.run({{ nodes: mermaidNodes }});
      }}

      window.__PRD_READY__ = true;
      document.title = "{title}";
    }}

    render().catch((err) => {{
      const pre = document.createElement("pre");
      pre.textContent = String(err && err.stack ? err.stack : err);
      document.body.appendChild(pre);
      window.__PRD_READY__ = true;
    }});
  </script>
</body>
</html>
"""


def find_browser(explicit: str | None) -> str:
    if explicit:
        path = Path(explicit)
        if path.exists():
            return str(path)
        raise FileNotFoundError(f"Browser not found: {explicit}")

    for candidate in BROWSER_CANDIDATES:
        if candidate.exists():
            return str(candidate)
    raise FileNotFoundError("No supported browser found. Install Edge or Chrome, or pass --browser.")


def build_html(markdown_text: str, title: str) -> str:
    return HTML_TEMPLATE.format(
        title=title,
        markdown_json=json.dumps(markdown_text, ensure_ascii=False),
    )


def print_pdf(browser: str, html_path: Path, pdf_path: Path) -> None:
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    commands = [
        [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--allow-file-access-from-files",
            f"--print-to-pdf={pdf_path}",
            "--print-to-pdf-no-header",
            "--virtual-time-budget=20000",
            html_path.as_uri(),
        ],
        [
            browser,
            "--headless",
            "--disable-gpu",
            "--allow-file-access-from-files",
            f"--print-to-pdf={pdf_path}",
            "--print-to-pdf-no-header",
            "--virtual-time-budget=20000",
            html_path.as_uri(),
        ],
    ]

    last_error = None
    for command in commands:
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode == 0 and pdf_path.exists():
            return
        last_error = result.stderr or result.stdout or f"Exit code: {result.returncode}"

    raise RuntimeError(f"Failed to generate PDF via browser. {last_error}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Export a Markdown PRD with Mermaid diagrams to PDF.")
    parser.add_argument("input", help="Path to the Markdown PRD file.")
    parser.add_argument("-o", "--output", help="Output PDF path.")
    parser.add_argument("--html", help="Optional output HTML path.")
    parser.add_argument("--browser", help="Path to Edge or Chrome executable.")
    args = parser.parse_args()

    input_path = Path(args.input).resolve()
    if not input_path.exists():
        raise FileNotFoundError(f"Markdown file not found: {input_path}")

    default_pdf = input_path.parent / "pdf" / f"{input_path.stem}.pdf"
    pdf_path = Path(args.output).resolve() if args.output else default_pdf
    html_path = Path(args.html).resolve() if args.html else pdf_path.with_suffix(".html")

    markdown_text = input_path.read_text(encoding="utf-8")
    html_text = build_html(markdown_text, input_path.stem)
    html_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.write_text(html_text, encoding="utf-8")

    browser = find_browser(args.browser)
    print_pdf(browser, html_path, pdf_path)
    print(str(pdf_path))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1)
