import pdfplumber
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

input_pdf = "input.pdf"
overlay_pdf = "overlay.pdf"
output_pdf = "output.pdf"

laparams = {
    "line_overlap": 0,  # 行の重なり具合（0〜1）
    "char_margin": 0,  # 文字間の距離（これ以下なら同じ単語とみなす）
    "line_margin": 0,  # 行間の距離（これ以下なら同じ段落とみなす）
    "word_margin": 0,  # 単語間の距離（これ以上なら別の単語とみなす）
    "boxes_flow": None,  # テキストボックスの流れ（Noneなら自動判定）
    "detect_vertical": False,  # 縦書き検出
    "all_texts": True,  # すべてのテキスト要素を対象にする
}

# 1ページ目の文字情報を抽出
char_data = []
with pdfplumber.open(input_pdf, laparams=laparams) as pdf:
    page = pdf.pages[0]
    # words = page.extract_words(
    #     x_tolerance=1,
    #     y_tolerance=1,
    #     keep_blank_chars=True,
    #     use_text_flow=True,
    #     horizontal_ltr=True,
    #     vertical_ttb=False,
    #     extra_attrs=["fontname", "size"],
    # )
    # for word in words:
    #     print(f"{word['text']} → x0:{word['x0']}, top:{word['top']}")
    # words = page.extract_text(
    #     x_tolerance=3,
    #     x_tolerance_ratio=None,
    #     y_tolerance=3,
    #     layout=True,
    #     x_density=7.25,
    #     y_density=13,
    #     line_dir_render=None,
    #     char_dir_render=None,
    # )
    print(page)

    for char in page.chars:
        char_data.append(
            {
                "text": char["text"],
                "x0": char["x0"],
                "top": char["top"],
                "x1": char["x1"],
                "bottom": char["bottom"],
                "fontname": char.get("fontname", ""),
                "size": char.get("size", 0),
            },
        )

import pprint

pprint.pprint(char_data)


# 座標を使って矩形描画
def create_overlay_pdf(char_data, filename):
    c = canvas.Canvas(filename, pagesize=A4)

    for char in char_data:
        x0 = char["x0"]
        y0 = A4[1] - char["top"]  # pdfplumberは上からの座標なので反転
        x1 = char["x1"]
        y1 = A4[1] - char["bottom"]

        width = x1 - x0
        height = y1 - y0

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
