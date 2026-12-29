"""Render the paper and summary from Markdown with Pandoc, Playwright and Chromium.

Run from any directory after generating scope_share.svg. Requires Lato and DejaVu Serif.
"""
import base64
import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CSS = """
@page{size:A4;margin:0}
*{box-sizing:border-box}
body{margin:0;color:#182d3a;font-family:"Lato","Liberation Sans",sans-serif;
-webkit-print-color-adjust:exact;print-color-adjust:exact}
section{width:210mm;height:296.8mm;padding:0 18mm;position:relative;break-after:page}
section:last-child{break-after:auto}
header,footer{position:absolute;left:18mm;right:18mm;display:flex;justify-content:space-between;align-items:center;
font-size:9pt;color:#346068;letter-spacing:.6pt;font-weight:700}
header{top:10mm;padding-bottom:3.5mm;border-bottom:1.3pt solid #147a75}
footer{bottom:9mm;border-top:.55pt solid #bbcdcd;padding-top:3mm;color:#506772}
article{position:absolute;top:23.5mm;left:18mm;right:18mm;font-size:11.5pt;line-height:1.41}
p{margin:0 0 .78em}
strong{font-weight:700;color:#162f40}
h1,h2,h3{line-height:1.21;margin:1em 0 .48em;color:#122f43;break-after:avoid}
h1,h2{font-family:"DejaVu Serif",serif;font-size:1.57em}
h1{font-size:2.04em;letter-spacing:-.55pt}
h3{font-size:1.26em;color:#116664}
article>*:first-child{margin-top:0}
a{color:#006863;text-decoration:underline;text-decoration-color:#8abcb5;text-underline-offset:2px}
code{font-size:.91em}
blockquote{background:#f1f6f6;padding:.7em 1em;border-left:3px solid #15716e;margin:1em 0}
blockquote p{margin:0}
img{width:100%;display:block}
table{width:100%;margin:0 0 1em;border-collapse:collapse;
font-size:.89em;line-height:1.28;font-variant-numeric:tabular-nums}
th{background:#214354;color:white;font-weight:700;text-align:left}
th,td{padding:.42em .49em;vertical-align:top}
td{border-bottom:1px solid #d2dede}
tr:nth-child(odd) td{background:#eff5f5}
tr td:first-child{font-weight:700}
.refs p{font-size:.906em;line-height:1.31;margin:0 0 .67em;padding-left:1.35em;text-indent:-1.35em}
.refs a{font-size:.95em}
"""
def render(browser, name):
    paper = name == "reference_version_note"
    title = "GIAB benchmark coverage and recall" if paper else "GIAB study in plain language"
    pages = (ROOT / (name + ".md")).read_text().split("<!-- page -->")
    html = f'<!doctype html><meta charset="utf-8"><title>{title}</title><style>{CSS}</style>'
    for num, source in enumerate(pages, 1):
        content = subprocess.run(["pandoc", "-f", "gfm", "-t", "html5", "--wrap=none"], input=source,
                                 capture_output=True, check=True, text=True).stdout
        content = content.replace('src="scope_share.svg"', 'src="data:image/svg+xml;base64,' +
                                  base64.b64encode((ROOT / "scope_share.svg").read_bytes()).decode() + '"' )
        cls = "refs" if paper and num == len(pages) else "text"
        tag = "RESEARCH ARTICLE" if paper else "PLAIN-LANGUAGE SUMMARY"
        html += f"""<section><header><span>GENOME IN A BOTTLE &nbsp; / &nbsp; {tag}</span>
        <span>29 DEC 2026</span></header><article class="{cls}">{content}</article>
        <footer><span>BENCHMARK COVERAGE AND RECALL &nbsp; / &nbsp; DRAFT</span>
        <span>{num:02} &nbsp; / &nbsp; {len(pages):02}</span></footer></section>"""
    page = browser.new_page()

    page.set_content(html, wait_until="load")
    sizes = page.evaluate("""async () => {
      await document.fonts.ready;
      for (const img of document.images) await img.decode();
      return Array.from(document.querySelectorAll('article'), a=>{
        const budget = a.nextElementSibling.getBoundingClientRect().top - a.getBoundingClientRect().top - 12;
        let sz = 11.8;
        a.style.fontSize=sz+'pt';
        while(a.scrollHeight>budget && sz>8){
          sz-=.05;a.style.fontSize=sz+'pt'
        }
        return [sz.toFixed(2), Math.round(budget-a.scrollHeight), a.scrollWidth-a.clientWidth];
      })
    }""")
    print(name, sizes)
    if any(float(sz) < 9 or gap < 0 or overflow > 1 for sz, gap, overflow in sizes):
        raise ValueError("revise pagination")
    page.pdf(path=str(ROOT / (name+".pdf")), prefer_css_page_size=True, print_background=True, tagged=True)
    page.close()


if __name__ == "__main__":
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM") or shutil.which("chromium"))
        for stem in ("reference_version_note", "plain_english_summary_and_audit"):
            render(browser, stem)
        browser.close()
