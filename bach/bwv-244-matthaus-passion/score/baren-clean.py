#!/usr/bin/env python3

import argparse
import os
import shlex
import subprocess
import sys

import cv2
import numpy as np

ow = sys.stdout.write


def safe_unlink(filename):
    try:
        os.unlink(filename)
    except OSError:
        pass


class BarenReiter:
    def __init__(
        self,
        in_pdf,
        out_pdf,
        begin_page,
        end_page,
        firstnum,
        tmpdir,
        dpi=360,
        jp2_ratio=65,
        max_jp2_ratio=150,
        black_point=192.0,
        white_point=226.0,
        ink_gamma=2.15,
        ink_boost=0.45,
        white_snap=244.0,
        codec="jp2",
        target_ratio=1.02,
        auto_size=True,
    ):
        self.rc = 0
        self.in_pdf = in_pdf
        self.out_pdf = out_pdf
        self.begin_page = begin_page
        self.end_page = end_page
        self.firstnum = firstnum
        self.tmpdir = tmpdir
        self.dpi = dpi
        self.jp2_ratio = jp2_ratio
        self.max_jp2_ratio = max_jp2_ratio
        self.black_point = black_point
        self.white_point = white_point
        self.ink_gamma = ink_gamma
        self.ink_boost = ink_boost
        self.white_snap = white_snap
        self.codec = codec
        self.target_ratio = target_ratio
        self.auto_size = auto_size

    def ok(self):
        return self.rc == 0

    def run(self):
        os.makedirs(self.tmpdir, exist_ok=True)
        for page_num in range(self.begin_page, self.end_page + 1):
            if self.ok():
                self.clean_page(page_num)
        if self.ok():
            self.merge()

    def clean_page(self, page_num):
        base = os.path.join(self.tmpdir, "baren-orig")
        pdf_page = f"{base}.pdf"
        png = f"{base}.png"
        png_clean = f"{base}-clean.png"
        jp2 = f"{base}-clean-r{self.jp2_ratio}.jp2"

        for path in (pdf_page, png, png_clean, jp2):
            safe_unlink(path)

        self.syscmd(["cpdf", "-o", pdf_page, self.in_pdf, str(page_num)])
        orig_size = os.path.getsize(pdf_page) if self.ok() and os.path.exists(pdf_page) else None

        resolution = None
        if self.ok():
            resolution = self.get_resolution(pdf_page)
            ow(f"resolution={resolution}\n")
            self.syscmd([
                "pdftoppm",
                "-f", "1",
                "-l", "1",
                "-r", str(self.dpi),
                "-png",
                "-singlefile",
                pdf_page,
                base,
            ])
        if self.ok():
            self.clean_png(png, png_clean)
        if self.ok():
            fn_pdf = self.page_num_get_pdf(page_num)
            self.image_to_pdf(png_clean, jp2, fn_pdf, resolution, orig_size=orig_size)

        for path in (pdf_page, png, png_clean, jp2):
            safe_unlink(path)

    def get_resolution(self, pdf_page):
        out_raw = subprocess.check_output(["pdfinfo", pdf_page])
        out = out_raw.decode("utf-8", errors="replace")
        lines = out.splitlines()
        ow(f"#lines={len(lines)}\n")
        for line in lines:
            if line.startswith("Page size:"):
                ss = line.split()
                w = float(ss[-4])
                h = float(ss[-2])
                return (w, h)
        raise RuntimeError(f"Could not parse Page size from pdfinfo for {pdf_page}")

    def clean_png(self, png, png_clean):
        src = cv2.imread(png, cv2.IMREAD_COLOR)
        if src is None:
            ow(f"Cannot read input image: {png}\n")
            self.rc = 1
            return

        b = src[:, :, 0].astype(np.float32)
        g = src[:, :, 1].astype(np.float32)
        r = src[:, :, 2].astype(np.float32)

        # Suppress pink/magenta highlighter (high R & B relative to G).
        min_rb = np.minimum(b, r)
        pink_excess = np.maximum(0.0, np.minimum(r, b) - g)
        gray = np.clip(min_rb - 0.35 * pink_excess, 0.0, 255.0)

        # Smooth illumination model scaled to DPI.
        sigma_bg = max(40.0, self.dpi * 0.33)
        background = cv2.GaussianBlur(gray, (0, 0), sigmaX=sigma_bg, sigmaY=sigma_bg)
        flat = np.clip(gray * (255.0 / np.maximum(background, 1.0)), 0.0, 255.0)

        # Darken ink/staves/text below black_point; lift paper/pencil haze above it.
        bp = max(1.0, self.black_point)
        wp = max(bp + 1.0, self.white_point)

        darkened = bp * np.power(np.clip(flat / bp, 0.0, 1.0), self.ink_gamma)
        lifted = bp + ((flat - bp) * (255.0 - bp) / (wp - bp))

        curved = np.where(
            flat <= bp,
            darkened,
            np.where(flat >= wp, 255.0, lifted),
        )

        # Protect thin vocal staves and lyrics from mid-gray washout via subtle local erosion.
        if self.ink_boost > 0.0:
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
            eroded = cv2.erode(curved.astype(np.uint8), kernel, iterations=1).astype(np.float32)
            ink_weight = np.clip((bp - flat) / max(bp - 40.0, 1.0), 0.0, 1.0)
            ink_weight = np.power(ink_weight, 0.7) * self.ink_boost
            curved = np.minimum(curved, curved * (1.0 - ink_weight) + eroded * ink_weight)

        # Mild unsharp mask, then feathered snap to pure white (255).
        blur = cv2.GaussianBlur(curved, (0, 0), 1.0)
        sharp = np.clip(curved + 0.30 * (curved - blur), 0.0, 255.0)

        mask = (sharp >= self.white_snap).astype(np.float32)
        mask = cv2.GaussianBlur(mask, (0, 0), 0.8)
        out = np.where(mask > 0.65, 255.0, sharp)

        cv2.imwrite(png_clean, out.astype(np.uint8))

    def _encode_jp2_pdf(self, png_clean, jp2, fn_pdf, pagesize, ratio):
        safe_unlink(jp2)
        self.syscmd([
            "opj_compress",
            "-i", png_clean,
            "-o", jp2,
            "-r", str(ratio),
        ])
        if not self.ok():
            return False
        self.syscmd([
            "img2pdf",
            "--pagesize", pagesize,
            jp2,
            "-o", fn_pdf,
        ])
        return self.ok()

    def image_to_pdf(self, png_clean, jp2, fn_pdf, resolution, orig_size=None):
        pagesize = f"{resolution[0]}ptx{resolution[1]}pt"
        if self.codec != "jp2":
            self.syscmd([
                "img2pdf",
                "--pagesize", pagesize,
                png_clean,
                "-o", fn_pdf,
            ])
            return

        ratio = self.jp2_ratio
        if not self._encode_jp2_pdf(png_clean, jp2, fn_pdf, pagesize, ratio):
            return

        if not self.auto_size or not orig_size:
            return

        budget = int(orig_size * self.target_ratio)
        current_size = os.path.getsize(fn_pdf)
        attempts = 0
        while current_size > budget and ratio < self.max_jp2_ratio and attempts < 8:
            attempts += 1
            next_ratio = min(self.max_jp2_ratio, int(ratio * 1.25) + 1)
            if next_ratio == ratio:
                break
            ratio = next_ratio
            jp2_try = f"{os.path.splitext(png_clean)[0]}-r{ratio}.jp2"
            pdf_try = f"{fn_pdf}.try.pdf"
            if not self._encode_jp2_pdf(png_clean, jp2_try, pdf_try, pagesize, ratio):
                safe_unlink(jp2_try)
                safe_unlink(pdf_try)
                self.rc = 0
                break
            try_size = os.path.getsize(pdf_try)
            ow(f"auto_size attempt={attempts} ratio={ratio} size={try_size} budget={budget}\n")
            if try_size < current_size:
                os.replace(pdf_try, fn_pdf)
                current_size = try_size
            else:
                safe_unlink(pdf_try)
            safe_unlink(jp2_try)

    def merge(self):
        cmd = ["cpdf", "-o", self.out_pdf]
        page_pdfs = [
            self.page_num_get_pdf(page_num)
            for page_num in range(self.begin_page, self.end_page + 1)
        ]
        cmd.extend(page_pdfs)
        self.syscmd(cmd)
        if self.ok():
            for fn in page_pdfs:
                safe_unlink(fn)

    def page_num_get_pdf(self, page_num):
        pn = page_num + (self.firstnum - self.begin_page)
        return os.path.join(self.tmpdir, f"baren-{pn:03d}.pdf")

    def syscmd(self, cmd):
        printable = " ".join(shlex.quote(part) for part in cmd)
        ow(f"syscmd: {printable}\n")
        proc = subprocess.run(cmd)
        if proc.returncode != 0:
            ow(f"Failed with rc={proc.returncode}\n")
            self.rc = proc.returncode


if __name__ == "__main__":
    parser = argparse.ArgumentParser("BarenReiter Clean")
    parser.add_argument("-i", required=True, help=".pdf input")
    parser.add_argument("-o", required=True, help=".pdf output")
    parser.add_argument("-b", type=int, default=1, help="First page")
    parser.add_argument("-e", type=int, default=1, help="Last page")
    parser.add_argument("-firstnum", type=int, default=1, help="First internal number")
    parser.add_argument("-tmpdir", default="/tmp", help="Temporary directory")
    parser.add_argument("-r", "--dpi", type=int, default=360, help="Render DPI")
    parser.add_argument("--jp2-ratio", type=int, default=65, help="Initial OpenJPEG ratio")
    parser.add_argument("--max-jp2-ratio", type=int, default=150, help="Max OpenJPEG ratio during auto-size")
    parser.add_argument("--black-point", type=float, default=192.0, help="Ink darkening ceiling")
    parser.add_argument("--white-point", type=float, default=226.0, help="Paper lift ceiling")
    parser.add_argument("--ink-gamma", type=float, default=2.15, help="Gamma (>1) for blacker ink")
    parser.add_argument("--ink-boost", type=float, default=0.45, help="Local erosion blend for thin staves/text")
    parser.add_argument("--white-snap", type=float, default=244.0, help="Snap threshold to 255")
    parser.add_argument("--codec", choices=["jp2", "flate"], default="jp2", help="PDF image stream")
    parser.add_argument(
        "--target-ratio",
        type=float,
        default=1.02,
        help="Max output/input page byte ratio when --auto-size is enabled",
    )
    parser.add_argument(
        "--no-auto-size",
        action="store_true",
        help="Disable automatic JP2 ratio stepping to match input page size",
    )
    args = parser.parse_args()
    ow(f"args={args}\n")

    p = BarenReiter(
        in_pdf=args.i,
        out_pdf=args.o,
        begin_page=args.b,
        end_page=args.e,
        firstnum=args.firstnum,
        tmpdir=args.tmpdir,
        dpi=args.dpi,
        jp2_ratio=args.jp2_ratio,
        max_jp2_ratio=args.max_jp2_ratio,
        black_point=args.black_point,
        white_point=args.white_point,
        ink_gamma=args.ink_gamma,
        ink_boost=args.ink_boost,
        white_snap=args.white_snap,
        codec=args.codec,
        target_ratio=args.target_ratio,
        auto_size=not args.no_auto_size,
    )
    p.run()
    sys.exit(p.rc)
