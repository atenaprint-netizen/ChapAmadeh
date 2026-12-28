# -*- coding: utf-8 -*-
"""چاپ‌آماده - آماده‌سازی عکس برای چاپ، نسخه توسعه‌یافته"""
import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageEnhance, ImageFilter, ImageOps, ImageTk

DPI = 300
RESAMPLE = getattr(Image, "Resampling", Image).LANCZOS


class CropDialog(tk.Toplevel):
    """پنجره برش با انتخاب ماوسی و بزرگ‌نمایی."""
    def __init__(self, parent, image):
        super().__init__(parent)
        self.title("برش عکس")
        self.geometry("850x650")
        self.minsize(500, 400)
        self.source = image.copy()
        self.zoom = 1.0
        self.tk_image = None
        self.rect = None
        self.start = None
        self.result = None

        bar = ttk.Frame(self, padding=6)
        bar.pack(fill="x")
        ttk.Button(bar, text="− کوچک‌نمایی", command=lambda: self.change_zoom(0.8)).pack(side="left", padx=3)
        ttk.Button(bar, text="۱۰۰٪", command=self.reset_zoom).pack(side="left", padx=3)
        ttk.Button(bar, text="+ بزرگ‌نمایی", command=lambda: self.change_zoom(1.25)).pack(side="left", padx=3)
        ttk.Label(bar, text="با ماوس محدوده موردنظر را روی عکس بکشید؛ چرخ ماوس هم زوم می‌کند.").pack(side="right")

        area = ttk.Frame(self)
        area.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(area, bg="#333333", cursor="cross")
        sx = ttk.Scrollbar(area, orient="horizontal", command=self.canvas.xview)
        sy = ttk.Scrollbar(area, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=sx.set, yscrollcommand=sy.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")
        area.rowconfigure(0, weight=1)
        area.columnconfigure(0, weight=1)

        bottom = ttk.Frame(self, padding=8)
        bottom.pack(fill="x")
        ttk.Button(bottom, text="لغو", command=self.destroy).pack(side="right", padx=4)
        ttk.Button(bottom, text="تأیید برش", command=self.accept).pack(side="right", padx=4)
        ttk.Button(bottom, text="پاک کردن محدوده", command=self.clear_selection).pack(side="left")

        self.canvas.bind("<ButtonPress-1>", self.begin_selection)
        self.canvas.bind("<B1-Motion>", self.drag_selection)
        self.canvas.bind("<ButtonRelease-1>", self.end_selection)
        self.canvas.bind("<MouseWheel>", self.mouse_zoom)
        self.canvas.bind("<Button-4>", lambda e: self.change_zoom(1.1))
        self.canvas.bind("<Button-5>", lambda e: self.change_zoom(0.9))
        self.redraw()
        self.transient(parent)
        self.grab_set()

    def redraw(self):
        w = max(1, int(self.source.width * self.zoom))
        h = max(1, int(self.source.height * self.zoom))
        shown = self.source.resize((w, h), RESAMPLE)
        self.tk_image = ImageTk.PhotoImage(shown)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=self.tk_image, anchor="nw", tags="photo")
        self.canvas.configure(scrollregion=(0, 0, w, h))
        self.rect = None

    def change_zoom(self, factor):
        self.zoom = min(5.0, max(0.1, self.zoom * factor))
        self.redraw()

    def reset_zoom(self):
        self.zoom = 1.0
        self.redraw()

    def mouse_zoom(self, event):
        self.change_zoom(1.1 if event.delta > 0 else 0.9)

    def begin_selection(self, event):
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        self.start = (x, y)
        if self.rect:
            self.canvas.delete(self.rect)
        self.rect = self.canvas.create_rectangle(x, y, x, y, outline="red", width=2, dash=(5, 3))

    def drag_selection(self, event):
        if self.start and self.rect:
            x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
            self.canvas.coords(self.rect, self.start[0], self.start[1], x, y)

    def end_selection(self, event):
        self.drag_selection(event)

    def clear_selection(self):
        if self.rect:
            self.canvas.delete(self.rect)
        self.rect = None
        self.start = None

    def accept(self):
        if not self.rect:
            messagebox.showinfo("برش", "ابتدا محدوده برش را با ماوس انتخاب کنید.", parent=self)
            return
        x1, y1, x2, y2 = self.canvas.coords(self.rect)
        left, right = sorted((int(x1 / self.zoom), int(x2 / self.zoom)))
        top, bottom = sorted((int(y1 / self.zoom), int(y2 / self.zoom)))
        left = max(0, min(self.source.width, left))
        right = max(0, min(self.source.width, right))
        top = max(0, min(self.source.height, top))
        bottom = max(0, min(self.source.height, bottom))
        if right - left < 2 or bottom - top < 2:
            messagebox.showwarning("برش", "محدوده انتخاب‌شده خیلی کوچک است.", parent=self)
            return
        self.result = self.source.crop((left, top, right, bottom))
        self.destroy()


class ChapAmadehApp:
    def __init__(self, root):
        self.root = root
        self.root.title("چاپ‌آماده | آماده‌سازی عکس برای چاپ")
        self.root.geometry("1050x720")
        self.root.minsize(820, 600)
        self.original = None
        self.current_path = None
        self.preview_photo = None
        self.preview_zoom = 1.0
        self.brightness = tk.DoubleVar(value=1.0)
        self.contrast = tk.DoubleVar(value=1.0)
        self.color = tk.DoubleVar(value=1.0)
        self.sharpness = tk.DoubleVar(value=1.0)
        self.denoise = tk.BooleanVar(value=False)
        self.paper = tk.StringVar(value="A4")
        self.orientation = tk.StringVar(value="خودکار")
        self.output_format = tk.StringVar(value="JPG")
        self.value_vars = {}
        self._build_ui()

    def _build_ui(self):
        top = ttk.Frame(self.root, padding=10)
        top.pack(fill="x")
        ttk.Label(top, text="چاپ‌آماده", font=("Tahoma", 18, "bold")).pack(side="right")
        ttk.Button(top, text="باز کردن عکس", command=self.open_image).pack(side="left", padx=3)
        ttk.Button(top, text="برش عکس", command=self.crop_image).pack(side="left", padx=3)
        ttk.Button(top, text="ذخیره خروجی", command=self.save_image).pack(side="left", padx=3)

        body = ttk.Frame(self.root, padding=(10, 0, 10, 10))
        body.pack(fill="both", expand=True)
        controls = ttk.LabelFrame(body, text="تنظیمات تصویر", padding=10)
        controls.pack(side="right", fill="y", padx=(10, 0))
        self._slider(controls, "روشنایی", self.brightness, 0.3, 2.0)
        self._slider(controls, "کنتراست", self.contrast, 0.3, 2.0)
        self._slider(controls, "اشباع رنگ", self.color, 0.0, 2.0)
        self._slider(controls, "وضوح", self.sharpness, 0.0, 3.0)

        ttk.Checkbutton(controls, text="کاهش نویز (ملایم)", variable=self.denoise,
                        command=self.update_preview).pack(anchor="e", pady=7)
        ttk.Separator(controls).pack(fill="x", pady=7)
        ttk.Label(controls, text="اندازه کاغذ").pack(anchor="e")
        for value in ("A4", "A5"):
            ttk.Radiobutton(controls, text=value, value=value, variable=self.paper,
                            command=self.update_preview).pack(anchor="e")
        ttk.Label(controls, text="جهت صفحه").pack(anchor="e", pady=(7, 0))
        for value in ("خودکار", "عمودی", "افقی"):
            ttk.Radiobutton(controls, text=value, value=value, variable=self.orientation,
                            command=self.update_preview).pack(anchor="e")
        ttk.Label(controls, text="قالب خروجی").pack(anchor="e", pady=(7, 0))
        ttk.Combobox(controls, textvariable=self.output_format,
                     values=("JPG", "PNG", "PDF"), state="readonly", width=12).pack(anchor="e")
        ttk.Button(controls, text="بازنشانی تنظیمات", command=self.reset_settings).pack(fill="x", pady=(12, 0))

        preview_frame = ttk.LabelFrame(body, text="پیش‌نمایش", padding=8)
        preview_frame.pack(side="left", fill="both", expand=True)
        zoombar = ttk.Frame(preview_frame)
        zoombar.pack(fill="x")
        ttk.Button(zoombar, text="−", width=4, command=lambda: self.change_preview_zoom(0.8)).pack(side="left")
        ttk.Button(zoombar, text="۱۰۰٪", command=self.reset_preview_zoom).pack(side="left", padx=4)
        ttk.Button(zoombar, text="+", width=4, command=lambda: self.change_preview_zoom(1.25)).pack(side="left")
        self.preview_canvas = tk.Canvas(preview_frame, bg="#555555", highlightthickness=0)
        self.preview_canvas.pack(fill="both", expand=True, pady=(6, 0))
        self.status = ttk.Label(self.root, text="آماده", anchor="w", padding=6)
        self.status.pack(fill="x", side="bottom")

    def _slider(self, parent, title, variable, minimum, maximum):
        frame = ttk.Frame(parent)
        frame.pack(fill="x", pady=4)
        ttk.Label(frame, text=title).pack(anchor="e")
        value_var = tk.StringVar(value="{:.2f}".format(variable.get()))
        self.value_vars[title] = value_var
        row = ttk.Frame(frame)
        row.pack(fill="x")
        scale = ttk.Scale(row, from_=minimum, to=maximum, variable=variable,
                          command=lambda value, vv=value_var: self._scale_changed(value, vv))
        scale.pack(side="left", fill="x", expand=True)
        entry = ttk.Entry(row, textvariable=value_var, width=7, justify="center")
        entry.pack(side="right", padx=(5, 0))
        entry.bind("<Return>", lambda e, v=variable, vv=value_var, lo=minimum, hi=maximum: self._entry_changed(v, vv, lo, hi))
        entry.bind("<FocusOut>", lambda e, v=variable, vv=value_var, lo=minimum, hi=maximum: self._entry_changed(v, vv, lo, hi))

    def _scale_changed(self, value, value_var):
        value_var.set("{:.2f}".format(float(value)))
        self.update_preview()

    def _entry_changed(self, variable, value_var, minimum, maximum):
        try:
            value = float(value_var.get().replace(",", "."))
            value = max(minimum, min(maximum, value))
            variable.set(value)
            value_var.set("{:.2f}".format(value))
            self.update_preview()
        except ValueError:
            value_var.set("{:.2f}".format(variable.get()))

    def open_image(self):
        path = filedialog.askopenfilename(
            title="انتخاب عکس",
            filetypes=[("فایل‌های تصویری", "*.jpg *.jpeg *.png *.bmp *.tif *.tiff *.webp"),
                       ("همه فایل‌ها", "*.*")]
        )
        if not path:
            return
        try:
            image = ImageOps.exif_transpose(Image.open(path))
            self.original = image.convert("RGB")
            self.current_path = path
            self.reset_settings()
            self.preview_zoom = 1.0
            self.update_preview()
            self.status.config(text="فایل باز شد: " + os.path.basename(path))
        except Exception as exc:
            messagebox.showerror("خطا", "باز کردن تصویر ممکن نشد:\n{}".format(exc))

    def crop_image(self):
        if self.original is None:
            messagebox.showinfo("توجه", "ابتدا یک عکس باز کنید.")
            return
        dialog = CropDialog(self.root, self.original)
        self.root.wait_window(dialog)
        if dialog.result is not None:
            self.original = dialog.result
            self.update_preview()
            self.status.config(text="برش عکس اعمال شد؛ فایل اصلی ذخیره‌نشده باقی مانده است.")

    def reset_settings(self):
        for variable in (self.brightness, self.contrast, self.color, self.sharpness):
            variable.set(1.0)
        for title, value in (("روشنایی", 1.0), ("کنتراست", 1.0), ("اشباع رنگ", 1.0), ("وضوح", 1.0)):
            if title in self.value_vars:
                self.value_vars[title].set("{:.2f}".format(value))
        self.denoise.set(False)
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
        if self.orientation.get() == "خودکار":
            if image.width > image.height:
                width_in, height_in = max(width_in, height_in), min(width_in, height_in)
        elif self.orientation.get() == "افقی":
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
        page.paste(image, ((page_w - image.width) // 2, (page_h - image.height) // 2))
        return page

    def update_preview(self):
        if self.original is None:
            self.preview_canvas.delete("all")
            return
        try:
            page = self.make_page()
            max_w = max(200, self.preview_canvas.winfo_width() - 30)
            max_h = max(200, self.preview_canvas.winfo_height() - 30)
            fit = min(max_w / page.width, max_h / page.height)
            factor = fit * self.preview_zoom
            shown = page.resize((max(1, int(page.width * factor)), max(1, int(page.height * factor))), RESAMPLE)
            self.preview_photo = ImageTk.PhotoImage(shown)
            self.preview_canvas.delete("all")
            cw = self.preview_canvas.winfo_width()
            ch = self.preview_canvas.winfo_height()
            self.preview_canvas.create_image(cw // 2, ch // 2, image=self.preview_photo, anchor="center")
        except Exception as exc:
            self.status.config(text="خطا در پیش‌نمایش: {}".format(exc))

    def change_preview_zoom(self, factor):
        self.preview_zoom = min(3.0, max(0.25, self.preview_zoom * factor))
        self.update_preview()

    def reset_preview_zoom(self):
        self.preview_zoom = 1.0
        self.update_preview()

    def save_image(self):
        if self.original is None:
            messagebox.showinfo("توجه", "ابتدا یک عکس باز کنید.")
            return
        fmt = self.output_format.get()
        extension = {"JPG": ".jpg", "PNG": ".png", "PDF": ".pdf"}[fmt]
        path = filedialog.asksaveasfilename(
            title="ذخیره خروجی", initialfile="chap_amadeh" + extension,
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


def main():
    root = tk.Tk()
    app = ChapAmadehApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
