"""Web reader for the paper -> docs/paper/index.html (GitHub Pages), in the thainowcast reader format.

pandoc reads the section files with a minimal preamble (the full main.tex preamble stalls pandoc),
figures are rendered to PNG, and the PDF is copied next to the page.
"""
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P, OUT = ROOT / "paper", ROOT / "docs/paper"
REPO = "https://github.com/thanatchon36/lottery-substitution-th"
TITLE = "Where Does the Demand Go? Legal Digital Lottery and Substitution toward Underground and Online Gambling in Thailand"
SUB = "Registered design, simulation evidence and exploratory estimates"
SECTIONS = ["intro", "background", "framework", "data", "strategy", "simulation", "prereg", "stage1", "results",
            "discussion"]
PREAMBLE = r"""\newcommand{\thw}[1]{#1}
\DeclareMathOperator{\E}{\mathbb{E}}
\newcommand{\Post}{\mathrm{Post}}
"""


def pandoc(tex: str, *extra: str) -> str:
    return subprocess.run(["pandoc", "-f", "latex", "-t", "html5", "--mathml", *extra],
                          input=tex, capture_output=True, text=True, cwd=P, check=True, timeout=300).stdout


def main():
    (OUT / "figures").mkdir(parents=True, exist_ok=True)
    for pdf in (P / "figures").glob("*.pdf"):
        subprocess.run(["pdftoppm", "-png", "-r", "200", "-singlefile", pdf, OUT / "figures" / pdf.stem], check=True)
    shutil.copy(P / "main.pdf", OUT / "paper.pdf")

    macros = (P / "tables/macros.tex").read_text()
    pre = PREAMBLE + macros
    abstract = pandoc(pre + (P / "sections/abstract.tex").read_text())
    body = "\n".join((P / f"sections/{s}.tex").read_text() for s in SECTIONS)
    appendix = (P / "sections/appendix.tex").read_text()
    tex = pre + r"\begin{document}" + body + "\n\\section*{References}\n\\bibliography{refs}\n" \
        + r"\appendix " + appendix + r"\end{document}"
    html = pandoc(tex, "--citeproc", "--bibliography=refs.bib", "--number-sections", "--section-divs",
                  "--toc", "--standalone", "--template", str(ROOT / "scripts/web_body.tpl"))
    toc, paper = html.split("<!--SPLIT-->", 1)
    paper = re.sub(r'<embed src="figures/([\w-]+)\.pdf"[^>]*>', r'<img src="figures/\1.png" alt="\1" loading="lazy">', paper)

    css = (ROOT / "scripts/web_reader.css").read_text()
    page = f"""<!doctype html>
<html lang="en" data-theme="auto">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Where Does the Demand Go?</title>
<meta name="description" content="Working paper: legal digital lottery and substitution toward underground and online gambling in Thailand.">
<meta name="author" content="Thanatchon Chongmankhong">
<style>
{css}
.paper img {{ max-width: 100%; height: auto; background: var(--plate); border-radius: 4px; }}
.paper table {{ border-collapse: collapse; font-size: 0.85rem; display: block; overflow-x: auto; max-width: 100%; }}
.paper td, .paper th {{ padding: 3px 8px; border-bottom: 1px solid var(--rule); }}
</style>
</head>
<body>
<div class="page">
<header class="masthead">
  <p class="kicker">Working paper · lottery-substitution-th</p>
  <h1>{TITLE}</h1>
  <p class="subtitle">{SUB}</p>
  <p class="byline">Thanatchon Chongmankhong · <a href="{REPO}">github.com/thanatchon36/lottery-substitution-th</a></p>
  <p class="meta"><b>December 2026 (version 2.0)</b> · lottery, illegal gambling, substitution, Google Trends, pre-registration, Thailand</p>
  <ul class="actions"><li><a href="paper.pdf">Download PDF</a></li><li><a href="{REPO}">Code and replication</a></li><li><a href="{REPO}/blob/main/PAP.md">Pre-analysis plan</a></li></ul>
</header>
<section class="abstract" aria-label="Abstract">
  <h2>Abstract</h2>
  <div class="abstract-body">{abstract}</div>
</section>
<nav class="toc" aria-label="Contents">
  <h2>Contents</h2>
  {toc}
</nav>
<article class="paper">
{paper}
</article>
</div>
</body>
</html>
"""
    (OUT / "index.html").write_text(page)
    (ROOT / "docs/.nojekyll").touch()
    print("web reader:", OUT / "index.html")


if __name__ == "__main__":
    main()
