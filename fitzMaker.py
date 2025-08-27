import fitz  # PyMuPDF
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

input_pdf = "input.pdf"
overlay_pdf = "overlay.pdf"
output_pdf = "output.pdf"

# 1ページ目の文字情報を抽出
doc = fitz.open(input_pdf)
page = doc[0]
char_data = []

for block in page.get_text("dict")["blocks"]:
    for line in block.get("lines", []):
        for span in line.get("spans", []):
            bbox = span["bbox"]  # [x0, y0, x1, y1]
            text = span["text"]
            size = span["size"]
            font = span["font"]
            # span単位の文字列を1文字ずつ分解
            x = bbox[0]
            for char in text:
                char_data.append(
                    {
                        "text": char,
                        "x0": x,
                        "y0": bbox[1],
                        "x1": x + size,
                        "y1": bbox[3],
                        "font": font,
                        "size": size,
                    },
                )
                x += size  # 仮のadvance width


# ReportLabで矩形描画
def create_overlay_pdf(char_data, filename):
    c = canvas.Canvas(filename, pagesize=A4)
    for char in char_data:
        x0 = char["x0"]
        y0 = A4[1] - char["y1"]  # PyMuPDFは上原点なので反転
        width = char["x1"] - char["x0"]
        height = char["y1"] - char["y0"]

        c.setStrokeColorRGB(1, 0, 0)
        c.rect(x0, y0, width, height, stroke=1, fill=0)
    c.showPage()
    c.save()


create_overlay_pdf(char_data, overlay_pdf)

# pypdfで重ね合わせ
from pypdf import PdfReader, PdfWriter


def overlay_pdfs(base_pdf_path, overlay_pdf_path, output_path):
    base_reader = PdfReader(base_pdf_path)
    overlay_reader = PdfReader(overlay_pdf_path)
    writer = PdfWriter()

    base_page = base_reader.pages[0]
    overlay_page = overlay_reader.pages[0]
    base_page.merge_page(overlay_page)
    writer.add_page(base_page)

    with open(output_path, "wb") as f:
        writer.write(f)


overlay_pdfs(input_pdf, overlay_pdf, output_pdf)
