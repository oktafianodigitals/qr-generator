"""QR Code Generator versi Tkinter. Jalankan: python qr_gui.py"""
import os
import tkinter as tk
from tkinter import filedialog, messagebox

from PIL import ImageTk

from qr_core import GROUPS, decode_text, encode_text, read_code, make_barcode, make_image, make_payload, media_url, start_server


class App:
    def __init__(self, root):
        self.root, self.file, self.image, self.server = root, None, None, None
        self.icon = None
        root.title("QR Code Generator")
        root.resizable(False, False)
        frame = tk.Frame(root, padx=16, pady=16)
        frame.pack()

        tk.Label(frame, text="Judul (opsional)").pack(anchor="w")
        self.title = tk.Entry(frame, width=50)
        self.title.pack(fill="x")
        tk.Label(frame, text="Deskripsi (teks / link / nomor)").pack(anchor="w", pady=(8, 0))
        self.desc = tk.Text(frame, width=50, height=4, undo=True)
        self.desc.pack()
        row = tk.Frame(frame)
        row.pack(pady=(4, 0))
        for label, fmt in (("Decode Hex", "hex"), ("Decode Base64", "base64"), ("Decode Biner", "biner")):
            tk.Button(row, text=label, command=lambda f=fmt: self.decode(f)).pack(side="left", padx=2)

        row = tk.Frame(frame)
        row.pack(pady=(4, 0))
        tk.Label(row, text="Group by (untuk encode)").pack(side="left")
        self.group = tk.StringVar(value="None")
        tk.OptionMenu(row, self.group, *GROUPS).pack(side="left")
        row = tk.Frame(frame)
        row.pack(pady=(4, 0))
        for label, fmt in (("Encode Hex", "hex"), ("Encode Base64", "base64"), ("Encode Biner", "biner")):
            tk.Button(row, text=label, command=lambda f=fmt: self.encode(f)).pack(side="left", padx=2)
        tk.Button(frame, text="Baca QR / barcode dari gambar",
                  command=self.read).pack(fill="x", pady=(4, 0))

        tk.Button(frame, text="Pilih gambar / video / audio",
                  command=self.pick).pack(fill="x", pady=(8, 0))
        self.file_label = tk.Label(frame, text="Belum ada file", fg="gray")
        self.file_label.pack()
        tk.Button(frame, text="Hapus file", command=self.clear_file).pack()

        tk.Button(frame, text="Pilih icon tengah (khusus QR)",
                  command=self.pick_icon).pack(fill="x", pady=(8, 0))
        self.icon_label = tk.Label(frame, text="Tanpa icon", fg="gray")
        self.icon_label.pack()
        tk.Button(frame, text="Hapus icon", command=self.clear_icon).pack()

        self.type = tk.StringVar(value="qr")
        types = tk.Frame(frame)
        types.pack(pady=(8, 0))
        for label, value in (("QR Code", "qr"), ("Code 128", "code128"), ("EAN-13", "ean13")):
            tk.Radiobutton(types, text=label, value=value, variable=self.type).pack(side="left")

        self.background = tk.StringVar(value="white")
        colors = tk.Frame(frame)
        colors.pack()
        tk.Label(colors, text="Background:").pack(anchor="w")
        for label, value in (("Putih", "white"), ("Hitam", "black"), ("Transparan-hitam", "transparent"),
                             ("Transparan-putih", "transparent-white")):
            tk.Radiobutton(colors, text=label, value=value,
                           variable=self.background).pack(anchor="w")

        tk.Button(frame, text="Buat Kode", command=self.generate).pack(fill="x", pady=8)
        self.preview = tk.Label(frame)
        self.preview.pack()
        self.info = tk.Label(frame, wraplength=360)
        self.info.pack()
        tk.Button(frame, text="Simpan PNG", command=self.save).pack(fill="x")

    def pick(self):
        path = filedialog.askopenfilename(filetypes=[
            ("Media", "*.png *.jpg *.jpeg *.gif *.webp *.mp4 *.webm *.mov *.mp3 *.wav *.m4a *.ogg"),
            ("Semua file", "*.*")])
        if path:
            self.file = path
            self.file_label.config(text=os.path.basename(path))

    def clear_file(self):
        self.file = None
        self.file_label.config(text="Belum ada file")

    def pick_icon(self):
        path = filedialog.askopenfilename(filetypes=[
            ("Gambar", "*.png *.jpg *.jpeg *.gif *.webp *.bmp *.ico"), ("Semua file", "*.*")])
        if path:
            self.icon = path
            self.icon_label.config(text=os.path.basename(path))

    def clear_icon(self):
        self.icon = None
        self.icon_label.config(text="Tanpa icon")

    def decode(self, fmt):
        """Ganti deskripsi dengan hasil decode (Ctrl+Z untuk membatalkan)."""
        try:
            result = decode_text(self.desc.get("1.0", "end").strip(), fmt)
        except ValueError as e:
            return messagebox.showerror("Gagal decode", str(e))
        self.set_desc(result)

    def encode(self, fmt):
        text = self.desc.get("1.0", "end-1c")
        if not text:
            return
        try:
            self.set_desc(encode_text(text, fmt, self.group.get()))
        except ValueError as e:
            messagebox.showerror("Group by", str(e))

    def read(self):
        path = filedialog.askopenfilename(filetypes=[
            ("Gambar", "*.png *.jpg *.jpeg *.gif *.webp *.bmp"), ("Semua file", "*.*")])
        if not path:
            return
        try:
            results = read_code(path)
        except Exception as e:
            return messagebox.showerror("Gagal membaca", str(e))
        self.set_desc("\n".join(text for _, text in results))
        messagebox.showinfo("Terbaca", ", ".join(kind for kind, _ in results))

    def set_desc(self, value):
        """Ganti isi deskripsi (bisa dibatalkan dengan Ctrl+Z)."""
        self.desc.config(autoseparators=False)
        self.desc.edit_separator()
        self.desc.delete("1.0", "end")
        self.desc.insert("1.0", value)
        self.desc.edit_separator()
        self.desc.config(autoseparators=True)

    def generate(self):
        title = self.title.get().strip()
        desc = self.desc.get("1.0", "end").strip()
        if not (desc or self.file):
            return messagebox.showwarning("Belum lengkap", "Isi deskripsi atau pilih file.")
        barcode_type = self.type.get()
        if barcode_type != "qr" and (self.file or not desc):
            return messagebox.showwarning("Barcode", "Barcode hanya untuk teks/angka. Hapus file atau pilih QR Code.")
        try:
            if barcode_type != "qr":
                self.image = make_barcode(title, desc, barcode_type, self.background.get())
                payload, kind = desc, barcode_type
            elif self.file:  # file diprioritaskan daripada teks deskripsi
                self.server = self.server or start_server()
                payload = media_url(self.server, title, self.file)
                kind = "Media (aktif selama aplikasi terbuka)"
            else:
                payload, kind = make_payload(title, desc)
            if barcode_type == "qr":
                self.image = make_image(title, payload, self.icon, self.background.get())
        except Exception as e:  # mis. teks terlalu panjang untuk QR
            return messagebox.showerror("Gagal", f"Kode tidak bisa dibuat.\n{e}")
        if barcode_type != "qr" and self.background.get() in ("black", "transparent-white"):
            messagebox.showwarning("Barcode", "Barcode berwarna putih sering tidak terbaca pemindai. Pakai putih jika akan di-scan.")
        thumb = self.image.copy()
        thumb.thumbnail((300, 320))
        self.photo = ImageTk.PhotoImage(thumb)
        self.preview.config(image=self.photo)
        self.info.config(text=f"Jenis: {kind}\n{payload[:120]}")

    def save(self):
        if not self.image:
            return messagebox.showinfo("Info", "Buat kode terlebih dahulu.")
        path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png")])
        if path:
            self.image.save(path)


if __name__ == "__main__":
    window = tk.Tk()
    App(window)
    window.mainloop()
