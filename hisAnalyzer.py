from pdfminer import utils
from pdfminer.converter import PDFPageAggregator
from pdfminer.layout import LAParams, LTChar


class TwDumpAggregator(PDFPageAggregator):
    def render_char(
        self,
        matrix,
        font,
        fontsize,
        scaling,
        rise,
        cid,
        ncs,
        graphicstate,
    ):
        print("foo")
        dx = super().render_char(
            matrix,
            font,
            fontsize,
            scaling,
            rise,
            cid,
            ncs,
            graphicstate,
        )
        print(f"matrix: {matrix}")
        print(f"dx:{dx}")
        return dx

    def render_string(self, textstate, seq, ncs, graphicstate):
        print("hoge")
        # print(textstate)
        # super().render_string(textstate, seq, ncs, graphicstate)
        # print(textstate)
        assert self.ctm is not None
        matrix = utils.mult_matrix(textstate.matrix, self.ctm)
        font = textstate.font
        fontsize = textstate.fontsize
        scaling = textstate.scaling * 0.01
        charspace = textstate.charspace * scaling
        wordspace = textstate.wordspace * scaling
        rise = textstate.rise
        assert font is not None
        # if font.is_multibyte():
        #     wordspace = 0
        print(f"wordspace: {wordspace}")
        dxscale = 0.001 * fontsize * scaling
        if font.is_vertical():
            print("vertical")
            textstate.linematrix = super().render_string_vertical(
                seq,
                matrix,
                textstate.linematrix,
                font,
                fontsize,
                scaling,
                charspace,
                wordspace,
                rise,
                dxscale,
                ncs,
                graphicstate,
            )
        else:
            print("horizontal")
            print(f"seq: {seq}")
            print(f"matrix: {matrix}")
            print(f"linematrix: {textstate.linematrix}")
            print(f"font: {font}")
            print(f"fontsize: {fontsize}")
            print(f"scaling: {scaling}")
            print(f"charspace: {charspace}")
            print(f"wordspace: {wordspace}")
            print(f"rise: {rise}")
            print(f"dxscale: {dxscale}")
            textstate.linematrix = self.render_string_horizontal(
                seq,
                matrix,
                textstate.linematrix,
                font,
                fontsize,
                scaling,
                charspace,
                wordspace,
                rise,
                dxscale,
                ncs,
                graphicstate,
            )

    def render_string_horizontal(
        self,
        seq,
        matrix,
        pos,
        font,
        fontsize,
        scaling,
        charspace,
        wordspace,
        rise,
        dxscale,
        ncs,
        graphicstate,
    ):
        (x, y) = pos
        needcharspace = False
        for obj in seq:
            print(f"obj: {obj}")
            if isinstance(obj, (int, float)):
                x -= obj * dxscale
                needcharspace = True
            elif isinstance(obj, bytes):
                cids = list(font.decode(obj))
                for index, cid in enumerate(cids):
                    if needcharspace:
                        x += charspace
                    x += self.render_char(
                        utils.translate_matrix(matrix, (x, y)),
                        font,
                        fontsize,
                        scaling,
                        rise,
                        cid,
                        ncs,
                        graphicstate,
                    )
                    print(f"cid: {cid}")
                    # cid == 32, 231 はスペース
                    # cid == 32 は元々書いてあってスペース
                    if cid in {32, 231} and wordspace:
                        x += wordspace
                    if cid == 32 and charspace and index < len(cids) - 1:
                        x += charspace
                    needcharspace = True
            else:
                # logger.warning(
                #     f"Cannot render horizontal string because {obj!r} is not a valid int, float or bytes.",
                # )
                print(
                    f"Cannot render horizontal string because {obj!r} is not a valid int, float or bytes.",
                )
        return (x, y)


from pdfminer.pdfdocument import PDFDocument
from pdfminer.pdfinterp import PDFPageInterpreter, PDFResourceManager


class LoggingInterpreter(PDFPageInterpreter):
    def do_Tw(self, space):
        print(f"[do_Tw] Tw: {space}")
        super().do_Tw(space)  # 元の処理を呼び出す

    def do_Tj(self, text):
        try:
            if isinstance(text, bytes):
                decoded = text.decode("shift_jis")
            else:
                decoded = str(text)
        except Exception as e:
            decoded = f"[decode error: {e}]"
        print(f"[do_Tj] Tj: {decoded}")
        super().do_Tj(text)  # 元の処理を呼び出す

    def process_page(self, page) -> None:
        print(f"mediabox: {page.mediabox}")
        print(f"resources: {page.resources}")
        print(f"contents: {page.contents}")
        super().process_page(page)


from pdfminer.pdfpage import PDFPage
from pdfminer.pdfparser import PDFParser


def dump_char(element, char_list):
    if isinstance(element, LTChar):
        print(
            f"Char '{element.get_text()}' at ({element.x0:.2f}, {element.x1:.2f})",
        )
        char_list.append(element)
    if hasattr(element, "_objs"):
        for obj in element._objs:
            dump_char(obj, char_list)


from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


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


def overlay_pdfs(base_pdf_path, overlay_pdf_path, output_path, page_num):
    base_reader = PdfReader(base_pdf_path)
    overlay_reader = PdfReader(overlay_pdf_path)
    writer = PdfWriter()

    base_page = base_reader.pages[page_num]
    overlay_page = overlay_reader.pages[0]
    base_page.merge_page(overlay_page)
    writer.add_page(base_page)

    with open(output_path, "wb") as f:
        writer.write(f)


def dump_pdf_text_ops(pdf_path):
    with open(pdf_path, "rb") as fp:
        parser = PDFParser(fp)
        doc = PDFDocument(parser)
        rsrcmgr = PDFResourceManager()
        laparams = LAParams()
        device = TwDumpAggregator(rsrcmgr, laparams=laparams)
        interpreter = LoggingInterpreter(rsrcmgr, device)

        for index, page in enumerate(PDFPage.create_pages(doc)):
            page_chars = []
            interpreter.process_page(page)
            layout = device.get_result()
            print("--- LTChar positions ---")
            for element in layout:
                dump_char(element, page_chars)

            input_pdf = "input.pdf"
            overlay_pdf = f"overlay{index}.pdf"
            output_pdf = f"output{index}.pdf"

            create_overlay_pdf(page_chars, overlay_pdf)
            overlay_pdfs(input_pdf, overlay_pdf, output_pdf, index)


dump_pdf_text_ops("input.pdf")
