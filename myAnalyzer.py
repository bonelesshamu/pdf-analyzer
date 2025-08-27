import io
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

import pprint

from pdfminer.high_level import extract_pages
from pdfminer.layout import (
    LAParams,
    LTAnno,
    LTChar,
    LTTextBoxHorizontal,
    LTTextLineHorizontal,
)
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

input_pdf = "input.pdf"
output_pdf = "output.pdf"

# 精度重視のレイアウト解析パラメータ
laparams = LAParams(
    char_margin=0.5,  # 文字間の距離が小さくても分離
    line_margin=0,  # 行間の距離が小さくても分離
    word_margin=0.1,  # 単語間の距離が小さくても分離
    boxes_flow=0,
    # detect_vertical=True,  # 縦書き検出
    # all_texts=True,  # すべてのテキスト要素を対象
)

anno_space_flag = False


def adjust_line_chars(text_line):
    global anno_space_flag
    space_flag = False
    delta = 0

    print(anno_space_flag)

    if not hasattr(text_line, "_objs"):
        return

    for char in text_line._objs:
        print(char)
        if isinstance(char, (LTTextLineHorizontal, LTTextBoxHorizontal)):
            adjust_line_chars(char)
            continue  # bbox を持たないオブジェクトはスキップ

        if not isinstance(char, LTChar):
            continue  # bbox を持たないオブジェクトはスキップ

        if space_flag:
            x0, y0, x1, y1 = char.bbox
            char.bbox = (x0 + delta, y0, x1 + delta, y1)
            print(char)

        if (
            not anno_space_flag
            and char.get_text() == " "
            and abs(char.adv - 0.5) < 1e-4
        ):
            x0, y0, x1, y1 = char.bbox
            char.bbox = (x0, y0, x1 + x1 - x0, y1)
            space_flag = True
            delta += x1 - x0
            print(char)


def extract_chars_recursively(layout_obj):
    chars = []
    if isinstance(layout_obj, LTChar):
        chars.append(layout_obj)
    elif hasattr(layout_obj, "_objs"):
        for child in layout_obj._objs:
            chars.extend(extract_chars_recursively(child))

    return chars


def checkLtAnnoSpace(layout_obj):
    global anno_space_flag
    if isinstance(layout_obj, LTAnno) and layout_obj.get_text() == "":
        anno_space_flag = True
    elif hasattr(layout_obj, "_objs"):
        for child in layout_obj._objs:
            checkLtAnnoSpace(child)


pages_chars = []
page_chars = []
first_page_layout = next(extract_pages(input_pdf, laparams=laparams))
page_chars = []
for element in first_page_layout:
    checkLtAnnoSpace(element)

for element in first_page_layout:
    # print(element)
    if isinstance(element, LTTextBoxHorizontal):
        adjust_line_chars(element)

    page_chars.extend(extract_chars_recursively(element))

pages_chars.append(page_chars)

pprint.pprint(pages_chars)


def widen_space_bbox(char, desired_width=12.0):
    x0, y0, x1, y1 = char.bbox
    current_width = x1 - x0
    if char.get_text() == " " and current_width < desired_width:
        # 強制的に右端を広げる
        x1 = x0 + desired_width
        char.bbox = (x0, y0, x1, y1)
    return char


def create_overlay_pdf(char_data, filename):
    c = canvas.Canvas(filename, pagesize=A4)

    for char in char_data:
        # スペース補正
        # char = widen_space_bbox(char, desired_width=12.0)
        if char.get_text() == " ":
            continue

        x0, y0, x1, y1 = char.bbox
        width = x1 - x0
        height = y1 - y0

        c.setStrokeColorRGB(1, 0, 0)
        c.rect(x0, y0, width, height, stroke=1, fill=0)

    c.showPage()
    c.save()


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


# 文字座標抽出済みの char_data を使って
create_overlay_pdf(pages_chars[0], "overlay.pdf")
overlay_pdfs(input_pdf, "overlay.pdf", output_pdf)
