from pdfminer.pdfdevice import PDFDevice
from pdfminer.pdfdocument import PDFDocument
from pdfminer.pdfinterp import PDFPageInterpreter, PDFResourceManager
from pdfminer.pdfpage import PDFPage
from pdfminer.pdfparser import PDFParser


class TJDumpDevice(PDFDevice):
    def __init__(self, rsrcmgr):
        super().__init__(rsrcmgr)
        self.text_state = None

    def begin_page(self, page, ctm):
        print(f"\n--- Page {page.pageid} ---")

    def render_string(
        self,
        textstate,
        seq,
        ncs,
        graphicstate,
    ) -> None:
        # assert self.ctm is not None
        # matrix = utils.mult_matrix(textstate.matrix, self.ctm)
        # font = textstate.font
        # fontsize = textstate.fontsize
        # scaling = textstate.scaling * 0.01
        # charspace = textstate.charspace * scaling
        # wordspace = textstate.wordspace * scaling
        # rise = textstate.rise
        # assert font is not None
        # # if font.is_multibyte():
        # #     wordspace = 0
        # dxscale = 0.001 * fontsize * scaling
        # if font.is_vertical():
        #     textstate.linematrix = super().render_string_vertical(
        #         seq,
        #         matrix,
        #         textstate.linematrix,
        #         font,
        #         fontsize,
        #         scaling,
        #         charspace,
        #         wordspace,
        #         rise,
        #         dxscale,
        #         ncs,
        #         graphicstate,
        #     )
        # else:
        #     textstate.linematrix = super().render_string_horizontal(
        #         seq,
        #         matrix,
        #         textstate.linematrix,
        #         font,
        #         fontsize,
        #         scaling,
        #         charspace,
        #         wordspace,
        #         rise,
        #         dxscale,
        #         ncs,
        #         graphicstate,
        #     )
        try:
            if isinstance(seq[0], bytes):
                decoded = seq[0].decode("shift_jis")
            else:
                decoded = str(seq)
        except Exception as e:
            decoded = f"[decode error: {e}]"

        print(f"[render_string] Text: {decoded}")
        print(f"  Tc: {textstate.charspace}, Tw: {textstate.wordspace}")
        # print(f"  Matrix: {matrix}")
        print(f"  GraphicState: {graphicstate}")
        super().render_string(
            textstate,
            seq,
            ncs,
            graphicstate,
        )

    def do_Tj(self, text):
        print(f"[do_Tj] Tj: {text}")
        super().do_Tj(text)  # 元の処理を呼び出す

    def do_TJ(self, array):
        print(f"[do_TJ] TJ: {array}")
        super().do_TJ(array)  # 元の処理を呼び出す

    def set_text_state(self, textstate):
        self.text_state = textstate


# PDFの読み込みと処理
def dump_pdf_text_ops(pdf_path):
    with open(pdf_path, "rb") as fp:
        parser = PDFParser(fp)
        doc = PDFDocument(parser)
        rsrcmgr = PDFResourceManager()
        device = TJDumpDevice(rsrcmgr)
        interpreter = PDFPageInterpreter(rsrcmgr, device)

        for page in PDFPage.create_pages(doc):
            interpreter.process_page(page)
            layout = device.get_result()  # ← PDFTextDeviceが構築したLTPageを取得
            print(layout)
            yield layout


# 実行例
dump_pdf_text_ops("input.pdf")
