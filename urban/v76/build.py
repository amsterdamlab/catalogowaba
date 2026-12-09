"""Arma la presentación final: incrusta fuentes e imágenes, genera PDF y capturas de revisión."""
import base64, re, sys, pathlib, urllib.request
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).parent
OUT = HERE.parent
NAME = "Urban-Clean-Propuesta-Prime-v7.8"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"

def fonts_css():
    css = (HERE / "fonts/g.css").read_text(encoding="utf-8")
    blocks = re.findall(r"/\* (\S+) \*/\s*(@font-face \{.*?\})", css, re.S)
    out = []
    cache = HERE / "fonts"
    for subset, block in blocks:
        if subset not in ("latin", "latin-ext"):
            continue
        url = re.search(r"url\((https://[^)]+\.woff2)\)", block).group(1)
        f = cache / url.rsplit("/", 1)[1]
        if not f.exists():
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            f.write_bytes(urllib.request.urlopen(req).read())
        b64 = base64.b64encode(f.read_bytes()).decode()
        out.append(block.replace(url, "data:font/woff2;base64," + b64))
    return "<style>" + "\n".join(out) + "</style>"

def build():
    html = (HERE / "src.html").read_text(encoding="utf-8")
    html = html.replace("<!--FONTS-->", fonts_css())
    def img(m):
        p = HERE / m.group(1)
        return "url(data:image/jpeg;base64," + base64.b64encode(p.read_bytes()).decode() + ")"
    html = re.sub(r"url\((img/[\w.]+)\)", img, html)
    dst = OUT / f"{NAME}.html"
    dst.write_text(html, encoding="utf-8")
    return dst

def render(dst, shots):
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome")
        pg = b.new_page(viewport={"width": 1920, "height": 1080})
        pg.goto(dst.as_uri() + "?print")
        pg.wait_for_timeout(1500)
        pg.pdf(path=str(OUT / f"{NAME}.pdf"), width="1920px", height="1080px", print_background=True)
        if shots:
            sd = HERE / "shots"; sd.mkdir(exist_ok=True)
            n = pg.evaluate("document.querySelectorAll('.slide').length")
            pg2 = b.new_page(viewport={"width": 1920, "height": 1080})
            for i in range(1, n + 1):
                pg2.goto(dst.as_uri() + f"?n={i}#{i}")
                pg2.wait_for_timeout(2600)
                pg2.screenshot(path=str(sd / f"s{i:02d}.png"))
        b.close()

if __name__ == "__main__":
    d = build()
    render(d, "--shots" in sys.argv)
    print("ok", d)
