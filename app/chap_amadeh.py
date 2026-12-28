# -*- coding: utf-8 -*-
"""
چاپ‌آماده - آماده‌سازی عکس برای چاپ با وضوح 300 DPI
سازگار با Python 3.8 و Pillow 9.5
"""
import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

DPI = 300
RESAMPLE = getattr(Image, "Resampling", Image).LANCZOS


class ChapAmadehApp:
    def __init__(self, root):
        self.root = root
        self.root.title("چاپ‌آماده | آماده‌سازی عکس برای چاپ")
        self.root.geometry("900x650")
        self.root.minsize(760, 560)

        self.original = None
        self.current_path = None
        self.preview_photo = None

        self.brightness = tk.DoubleVar(value=1.0)
        self.contrast = tk.DoubleVar(value=1.0)
        self.color = tk.DoubleVar(value=1.0)
        self.sharpness = tk.DoubleVar(value=1.0)
        self.denoise = tk.BooleanVar(value=False)
        self.paper = tk.StringVar(value="A4")
        self.orientation = tk.StringVar(value="خودکار")
        self.output_format = tk.StringVar(value="JPG")

        self._build_ui()

    def _build_ui(self):
        top = ttk.Frame(self.root, padding=10)
        top.pack(fill="x")
        ttk.Label(top, text="چاپ‌آماده", font=("Tahoma", 18, "bold")).pack(side="right")
        ttk.Button(top, text="باز کردن عکس", command=self.open_image).pack(side="left", padx=4)
        ttk.Button(top, text="ذخیره خروجی", command=self.save_image).pack(side="left", padx=4)

        body = ttk.Frame(self.root, padding=(10, 0, 10, 10))
        body.pack(fill="both", expand=True)

        controls = ttk.LabelFrame(body, text="تنظیمات تصویر", padding=10)
        controls.pack(side="right", fill="y", padx=(10, 0))

        self._slider(controls, "روشنایی", self.brightness, 0.3, 2.0)
        self._slider(controls, "کنتراست", self.contrast, 0.3, 2.0)
        self._slider(controls, "اشباع رنگ", self.color, 0.0, 2.0)
        self._slider(controls, "وضوح", self.sharpness, 0.0, 3.0)

        ttk.Checkbutton(controls, text="کاهش نویز (ملایم)", variable=self.denoise,
                        command=self.update_preview).pack(anchor="e", pady=8)

        ttk.Separator(controls).pack(fill="x", pady=8)
        ttk.Label(controls, text="اندازه کاغذ").pack(anchor="e")
        for value in ("A4", "A5"):
            ttk.Radiobutton(controls, text=value, value=value, variable=self.paper,
                            command=self.update_preview).pack(anchor="e")

        ttk.Label(controls, text="جهت صفحه").pack(anchor="e", pady=(8, 0))
        for value in ("خودکار", "عمودی", "افقی"):
            ttk.Radiobutton(controls, text=value, value=value, variable=self.orientation,
                            command=self.update_preview).pack(anchor="e")

        ttk.Label(controls, text="قالب خروجی").pack(anchor="e", pady=(8, 0))
        ttk.Combobox(controls, textvariable=self.output_format,
                     values=("JPG", "PNG", "PDF"), state="readonly",
                     width=12).pack(anchor="e")

        ttk.Button(controls, text="بازنشانی تنظیمات",
                   command=self.reset_settings).pack(fill="x", pady=(14, 0))

        preview_frame = ttk.LabelFrame(body, text="پیش‌نمایش", padding=8)
        preview_frame.pack(side="left", fill="both", expand=True)
        self.preview = ttk.Label(preview_frame, text="برای شروع، یک عکس باز کنید.",
                                 anchor="center")
        self.preview.pack(fill="both", expand=True)

        self.status = ttk.Label(self.root, text="آماده", anchor="w", padding=6)
        self.status.pack(fill="x", side="bottom")

    def _slider(self, parent, title, variable, minimum, maximum):
        frame = ttk.Frame(parent)
        frame.pack(fill="x", pady=5)
        ttk.Label(frame, text=title).pack(anchor="e")
        scale = ttk.Scale(frame, from_=minimum, to=maximum, variable=variable,
                          command=lambda _value: self.update_preview())
        scale.pack(fill="x")

    def open_image(self):
        path = filedialog.askopenfilename(
            title="انتخاب عکس",
            filetypes=[("فایل‌های تصویری", "*.jpg *.jpeg *.png *.bmp *.tif *.tiff *.webp"),
                       ("همه فایل‌ها", "*.*")]
        )
        if not path:
            return
        try:
            image = Image.open(path)
            image = ImageOps.exif_transpose(image)
            self.original = image.convert("RGB")
            self.current_path = path
            self.reset_settings(keep_image=True)
            self.status.config(text="فایل باز شد: " + os.path.basename(path))
        except Exception as exc:
            messagebox.showerror("خطا", "باز کردن تصویر ممکن نشد:\n{}".format(exc))

    def reset_settings(self, keep_image=False):
        self.brightness.set(1.0)
        self.contrast.set(1.0)
        self.color.set(1.0)
        self.sharpness.set(1.0)
        self.denoise.set(False)
        if keep_image and self.original is not None:
            self.update_preview()

    def make_adjusted(self):
        if self.original is None:
            return None
        image = self.original.copy()
        image = ImageEnhance.Brightness(image).enhance(self.brightness.get())
        image = ImageEnhance.Contrast(image).enhance(self.contrast.get())
        image = ImageEnhance.Color(image).enhance(self.color.get())
        image = ImageEnhance.Sharpness(image).enhance(self.sharpness.get())
        if self.denoise.get():
            image = image.filter(ImageFilter.MedianFilter(size=3))
        return image

    def page_size_pixels(self, image):
        sizes = {"A4": (8.27, 11.69), "A5": (5.83, 8.27)}
        width_in, height_in = sizes[self.paper.get()]
        orientation = self.orientation.get()
        if orientation == "خودکار":
            if image.width > image.height:
                width_in, height_in = max(width_in, height_in), min(width_in, height_in)
        elif orientation == "افقی":
            width_in, height_in = max(width_in, height_in), min(width_in, height_in)
        else:
            width_in, height_in = min(width_in, height_in), max(width_in, height_in)
        return int(round(width_in * DPI)), int(round(height_in * DPI))

    def make_page(self):
        image = self.make_adjusted()
        if image is None:
            return None
        page_w, page_h = self.page_size_pixels(image)
        image.thumbnail((page_w, page_h), RESAMPLE)
        page = Image.new("RGB", (page_w, page_h), "white")
        x = (page_w - image.width) // 2
        y = (page_h - image.height) // 2
        page.paste(image, (x, y))
        return page

    def update_preview(self):
        if self.original is None:
            return
        try:
            page = self.make_page()
            page.thumbnail((650, 520), RESAMPLE)
            self.preview_photo = ImageTk.PhotoImage(page)
            self.preview.configure(image=self.preview_photo, text="")
        except Exception as exc:
            self.status.config(text="خطا در پیش‌نمایش: {}".format(exc))

    def save_image(self):
        if self.original is None:
            messagebox.showinfo("توجه", "ابتدا یک عکس باز کنید.")
            return
        fmt = self.output_format.get()
        extension = {"JPG": ".jpg", "PNG": ".png", "PDF": ".pdf"}[fmt]
        initial = "chap_amadeh" + extension
        path = filedialog.asksaveasfilename(
            title="ذخیره خروجی", initialfile=initial,
            defaultextension=extension,
            filetypes=[("{} فایل".format(fmt), "*" + extension)]
        )
        if not path:
            return
        try:
            page = self.make_page()
            if fmt == "PDF":
                page.save(path, "PDF", resolution=DPI)
            elif fmt == "JPG":
                page.save(path, "JPEG", quality=95, dpi=(DPI, DPI), optimize=True)
            else:
                page.save(path, "PNG", dpi=(DPI, DPI), optimize=True)
            self.status.config(text="ذخیره شد: " + os.path.basename(path))
            messagebox.showinfo("انجام شد", "فایل با وضوح 300 DPI ذخیره شد.")
        except Exception as exc:
            messagebox.showerror("خطا", "ذخیره فایل انجام نشد:\n{}".format(exc))


# PhotoImage از ماژول ImageTk بارگذاری می‌شود.
from PIL import ImageTk


def main():
    root = tk.Tk()
    ChapAmadehApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
