"""Combine the 1:1 SVGs into a bookmarked A4 fit book with a scale audit."""

from templates import ROOT, REG
import fitz


def book():
    d = fitz.open()
    toc = []
    mm = 72 / 25.4
    for i, (k, s) in enumerate(REG.items(), 1):
        p = ROOT / "library" / (s["side"] + "s") / k / "face.svg"
        img = fitz.open(stream=p.read_bytes(), filetype="svg")
        page = fitz.open(stream=img.convert_to_pdf(), filetype="pdf")
        out = d.new_page(width=210 * mm, height=297 * mm)
        out.show_pdf_page(out.rect, page, 0, keep_proportion=False)
        toc.append([1, k + "    " + s["name"], i])
    d.set_toc(toc)
    d.set_metadata(
        {
            "title": "HandPack C05  |  Device datum sheets",
            "author": "HandPack",
            "subject": "Assembly-coordinate fit gauges, A4 at actual size",
        }
    )
    d.save(ROOT / "faces.pdf", garbage=4, deflate=True)
    d.close()
    with fitz.open(ROOT / "faces.pdf") as q:
        assert len(q) == len(REG)
        for k, p in zip(REG, q):
            lines = [
                c["rect"].width / mm
                for c in p.get_drawings()
                if abs(c["rect"].y0 / mm - 275) < 0.05 and c["rect"].width / mm > 85
            ]
            assert any(abs(a - 100) < 0.02 for a in lines), (k, lines)
            assert k in p.get_text() and "100 mm" in p.get_text(), k
            assert (
                abs(p.rect.width / mm - 210) < 0.005
                and abs(p.rect.height / mm - 297) < 0.005
            )
        print(len(q), "pages, calibrated")


if __name__ == "__main__":
    book()
