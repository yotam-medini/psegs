#!/usr/bin/env python

import argparse
import os
import subprocess
import sys

import cv2
import numpy as np

ow = sys.stdout.write

def safe_unlink(filename):
    try:
        os.unlink(filename)
    except:
        pass

class BarenReiter:
    def __init__(self, in_pdf, out_pdf, begin_page, end_page, firstnum, tmpdir):
        self.rc = 0
        self.in_pdf = in_pdf
        self.out_pdf = out_pdf
        self.begin_page = begin_page
        self.end_page = end_page
        self.firstnum = firstnum
        self.tmpdir = tmpdir

    def ok(self):
        return self.rc == 0

    def run(self):
        for page_num in range(self.begin_page, self.end_page + 1):
            if self.ok():
                self.clean_page(page_num)
        if self.ok():
            self.merge()

    def clean_page(self, page_num):
        base = f"{self.tmpdir}/baren-orig"
        pdf_page = f"{base}.pdf"
        png = f"{base}.png"
        png_clean = f"{base}-clean.png"
        if True:
            safe_unlink(pdf_page)
            safe_unlink(png)
            safe_unlink(png_clean)
        self.syscmd(f"cpdf -o {pdf_page} {self.in_pdf} {page_num}")
        if self.ok():
            resolution = self.get_resolution(pdf_page)
            ow(f"resolution={resolution}\n")
            pcmd = "pdftoppm -f 1 -l 1 -r 360 -png"
            cmd = f"{pcmd} -singlefile {pdf_page} {base}"
            self.syscmd(cmd)
        if self.ok():
            self.clean_png(png, png_clean)
        if self.ok():
            fn_pdf = self.page_num_get_pdf(page_num)
            self.png_to_pdf(png_clean, fn_pdf, resolution)
        if False:
            safe_unlink(pdf_page)
            safe_unlink(png)
            safe_unlink(png_clean)


    def get_resolution(self, pdf_page):
        out_raw = subprocess.check_output((f"pdfinfo {pdf_page}").split())
        out = out_raw.decode("utf-8")
        lines = out.split('\n')
        ow(f"#lines={len(lines)}\n")
        w = h = None
        f = filter(lambda line: line.startswith("Page size:"), lines)
        line = list(f)[0].strip()
        # Example: Page size:       500.6 x 743.4 pts
        ss = line.split()
        h = float(ss[-2])
        w = float(ss[-4])
        return (w, h)

    def clean_png(self, png, png_clean):
        src = cv2.imread(png, cv2.IMREAD_COLOR)
        if src is None:
            ow("Cannot read input image")
            self.ok = 1

        if self.ok():
            # BGR: retain the minimum of blue and red.
            # This suppresses magenta/pink highlighter.
            gray = np.minimum(src[:, :, 0], src[:, :, 2]).astype(
                np.float32
            )

            # Estimate slowly varying paper illumination.
            # At 400 DPI, sigma=120 pixels.
            background = cv2.GaussianBlur(
                gray, (0, 0), sigmaX=120, sigmaY=120
            )

            # Flatten the background and make paper nearly white.
            flat = np.clip(
                gray * (250.0 / np.maximum(background, 1.0)),
                0, 255
            )

            if False:
              # Whiten the remaining gray paper/background.
              # Preserve dark notation; progressively lift lighter pixels.
              white_point = 235.0
              flat = np.clip(
                  255.0 - (255.0 - flat) *
                  (255.0 - 180.0) / (255.0 - white_point),
                  0, 255
              )

            # Lift light gray pixels toward white, preserving dark pixels.
            black_point = 180.0
            white_point = 235.0

            lifted = black_point + (
                (flat - black_point) *
                (255.0 - black_point) /
                (white_point - black_point)
            )

            flat = np.where(
                flat <= black_point, flat,
                np.where(flat >= white_point, 255.0, lifted)
            )


            # Mild unsharp masking.
            blur = cv2.GaussianBlur(flat, (0, 0), 1.3)
            sharp = np.clip(flat + 0.45 * (flat - blur), 0, 255)

            cv2.imwrite(png_clean, sharp.astype(np.uint8))


    def OLD_png_to_pdf(self, png_clean, fn_pdf, resolution):
        self.syscmd(f"oxipng -o 6 --quiet {png_clean}")
        if self.ok():
            pagesize = f"{resolution[0]}ptx{resolution[1]}pt"
            cmd = f"img2pdf --pagesize {pagesize} {png_clean} -o {fn_pdf}"
            self.syscmd(cmd)

    def png_to_pdf(self, png_clean, fn_pdf, resolution):
        png_4bit = png_clean.replace(".png", "-4bit.png")

        self.syscmd(
            f"convert {png_clean} -depth 4 {png_4bit}"
        )
        if self.ok():
            pagesize = f"{resolution[0]}ptx{resolution[1]}pt"
            cmd = (f"img2pdf --pagesize {pagesize} {png_4bit} -o {fn_pdf}")
            self.syscmd(cmd)

    def merge(self):
        cmd = f"cpdf -o {self.out_pdf}"
        for page_num in range(self.begin_page, self.end_page + 1):
            cmd += (' ' + self.page_num_get_pdf(page_num))
        self.syscmd(cmd)
        if False and self.ok():
            for page_num in range(self.begin_page, self.end_page + 1):
                safe_unlink(self.page_num_get_pdf(page_num))

    def page_num_get_pdf(self, page_num):
        pn = page_num + (self.firstnum - self.begin_page)
        fn_pdf = f"{self.tmpdir}/baren-{pn:03d}.pdf"
        return fn_pdf

    def syscmd(self, cmd):
        ow(f"syscmd: {cmd}\n")
        rc = os.system(cmd)
        if rc != 0:
            ow(f"Failed with rc={rc}\n")
            self.rc = rc


if __name__ == "__main__":
    rc = 0
    parser = argparse.ArgumentParser("BarenReiter Clean")
    parser.add_argument("-i", required=True, help=".pdf input")
    parser.add_argument("-o", required=True, help=".pdf output")
    parser.add_argument("-b", type=int, default=1, help="First page");
    parser.add_argument("-e", type=int, default=1, help="Last page");
    parser.add_argument("-firstnum", default=1, help="first internal number");
    parser.add_argument("-tmpdir", default="/tmp", help="temporary directory")
    args = parser.parse_args()
    ow(f"args={args}\n")
    p = BarenReiter(args.i, args.o, args.b, args.e, args.firstnum, args.tmpdir)
    p.run()
    rc = p.rc
    sys.exit(rc)
