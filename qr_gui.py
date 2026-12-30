"""QR Code Generator versi Tkinter. Jalankan: python qr_gui.py"""
import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import ImageTk

from qr_core import (
    GROUPS,
    decode_text,
    encode_text,
    make_barcode,
    make_image,
    make_payload,
    media_url,
    read_code,
    start_server,
)


class App:
    def __init__(self, root):
        self.root = root
        self.file = None
        self.image = None
        self.server = None
        self.icon = None
        self.photo = None

        root.title("QR Code & Barcode Generator")
        root.resizable(False, False)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)

        style = ttk.Style()
        # Gunakan tema native bila tersedia agar tampilan lebih rapi di tiap OS.
        preferred = ("vista", "xpnative", "clam", style.theme_use())
        for theme in preferred:
            if theme in style.theme_names():
                try:
                    style.theme_use(theme)
                    break
                except tk.TclError:
                    continue
        style.configure("App.TFrame", padding=12)
        style.configure("Section.TLabelframe", padding=10)
        style.configure("Section.TLabelframe.Label", font=("Segoe UI", 9, "bold"))
        style.configure("Muted.TLabel", foreground="#666666")
        style.configure("Accent.TButton", font=("Segoe UI", 9, "bold"))

        main = ttk.Frame(root, style="App.TFrame")
        main.grid(row=0, column=0, sticky="nsew")
        main.columnconfigure(0, weight=1)

        header = ttk.Frame(main)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="QR Code & Barcode Generator", font=("Segoe UI", 14, "bold")).grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(
            header,
            text="Buat QR/barcode, encode-decode teks, dan baca kode dari gambar.",
            style="Muted.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        # --- Konten ---
        content = ttk.LabelFrame(main, text="Isi Kode", style="Section.TLabelframe")
        content.grid(row=1, column=0, sticky="ew")
        content.columnconfigure(1, weight=1)

        ttk.Label(content, text="Judul").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=(0, 6))
        self.title = ttk.Entry(content, width=52)
        self.title.grid(row=0, column=1, sticky="ew", pady=(0, 6))

        ttk.Label(content, text="Deskripsi").grid(row=1, column=0, sticky="nw", padx=(0, 8), pady=(0, 6))
        desc_wrap = ttk.Frame(content)
        desc_wrap.grid(row=1, column=1, sticky="ew", pady=(0, 6))
        desc_wrap.columnconfigure(0, weight=1)
        self.desc = tk.Text(desc_wrap, width=52, height=5, undo=True, wrap="word", relief="solid", borderwidth=1)
        self.desc.grid(row=0, column=0, sticky="ew")
        desc_scroll = ttk.Scrollbar(desc_wrap, orient="vertical", command=self.desc.yview)
        desc_scroll.grid(row=0, column=1, sticky="ns")
        self.desc.configure(yscrollcommand=desc_scroll.set)
        ttk.Label(content, text="Teks, link, nomor, atau data untuk di-encode/decode.", style="Muted.TLabel").grid(
            row=2, column=1, sticky="w", pady=(0, 8)
        )

        tools = ttk.Frame(content)
        tools.grid(row=3, column=0, columnspan=2, sticky="ew")
        tools.columnconfigure(0, weight=1)

        decode_row = ttk.Frame(tools)
        decode_row.grid(row=0, column=0, sticky="w")
        ttk.Label(decode_row, text="Decode:", width=8).pack(side="left")
        for label, fmt in (("Hex", "hex"), ("Base64", "base64"), ("Biner", "biner")):
            ttk.Button(decode_row, text=label, width=8, command=lambda f=fmt: self.decode(f)).pack(
                side="left", padx=(0, 4)
            )

        encode_row = ttk.Frame(tools)
        encode_row.grid(row=1, column=0, sticky="w", pady=(6, 0))
        ttk.Label(encode_row, text="Encode:", width=8).pack(side="left")
        for label, fmt in (("Hex", "hex"), ("Base64", "base64"), ("Biner", "biner")):
            ttk.Button(encode_row, text=label, width=8, command=lambda f=fmt: self.encode(f)).pack(
                side="left", padx=(0, 4)
            )
        ttk.Label(encode_row, text="Group by:").pack(side="left", padx=(10, 4))
        self.group = tk.StringVar(value="None")
        self.group_box = ttk.Combobox(encode_row, textvariable=self.group, values=list(GROUPS.keys()), width=10, state="readonly")
        self.group_box.pack(side="left")

        action_row = ttk.Frame(tools)
        action_row.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        ttk.Button(action_row, text="Baca QR / barcode dari gambar...", command=self.read).pack(side="left")
        ttk.Label(action_row, text="Ctrl+Z untuk membatalkan perubahan teks.", style="Muted.TLabel").pack(
            side="left", padx=(10, 0)
        )

        # --- Lampiran ---
        attach = ttk.LabelFrame(main, text="Lampiran (Opsional)", style="Section.TLabelframe")
        attach.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        attach.columnconfigure(1, weight=1)

        ttk.Label(attach, text="File media").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=4)
        file_row = ttk.Frame(attach)
        file_row.grid(row=0, column=1, sticky="ew", pady=4)
        file_row.columnconfigure(1, weight=1)
        ttk.Button(file_row, text="Pilih file...", command=self.pick).grid(row=0, column=0, sticky="w")
        self.file_label = ttk.Label(file_row, text="Belum ada file", style="Muted.TLabel")
        self.file_label.grid(row=0, column=1, sticky="w", padx=8)
        ttk.Button(file_row, text="Hapus", command=self.clear_file).grid(row=0, column=2, sticky="e")

        ttk.Label(attach, text="Icon tengah").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=4)
        icon_row = ttk.Frame(attach)
        icon_row.grid(row=1, column=1, sticky="ew", pady=4)
        icon_row.columnconfigure(1, weight=1)
        ttk.Button(icon_row, text="Pilih icon...", command=self.pick_icon).grid(row=0, column=0, sticky="w")
        self.icon_label = ttk.Label(icon_row, text="Tanpa icon (khusus QR)", style="Muted.TLabel")
        self.icon_label.grid(row=0, column=1, sticky="w", padx=8)
        ttk.Button(icon_row, text="Hapus", command=self.clear_icon).grid(row=0, column=2, sticky="e")

        # --- Pengaturan ---
        settings = ttk.LabelFrame(main, text="Pengaturan", style="Section.TLabelframe")
        settings.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        settings.columnconfigure(1, weight=1)

        ttk.Label(settings, text="Jenis kode").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=4)
        type_row = ttk.Frame(settings)
        type_row.grid(row=0, column=1, sticky="w", pady=4)
        self.type = tk.StringVar(value="qr")
        for label, value in (("QR Code", "qr"), ("Code 128", "code128"), ("EAN-13", "ean13")):
            ttk.Radiobutton(type_row, text=label, value=value, variable=self.type).pack(side="left", padx=(0, 12))

        ttk.Label(settings, text="Background").grid(row=1, column=0, sticky="nw", padx=(0, 8), pady=4)
        bg_row = ttk.Frame(settings)
        bg_row.grid(row=1, column=1, sticky="w", pady=4)
        self.background = tk.StringVar(value="white")
        bg_options = [
            ("Putih", "white"),
            ("Hitam", "black"),
            ("Transparan (kode hitam)", "transparent"),
            ("Transparan (kode putih)", "transparent-white"),
        ]
        for i, (label, value) in enumerate(bg_options):
            ttk.Radiobutton(bg_row, text=label, value=value, variable=self.background).grid(
                row=i // 2, column=i % 2, sticky="w", padx=(0, 16), pady=2
            )

        # --- Aksi utama ---
        actions = ttk.Frame(main)
        actions.grid(row=4, column=0, sticky="ew", pady=(10, 0))
        actions.columnconfigure(0, weight=1)
        ttk.Button(actions, text="Buat Kode", style="Accent.TButton", command=self.generate).grid(
            row=0, column=0, sticky="ew"
        )

        # --- Pratinjau ---
        preview_box = ttk.LabelFrame(main, text="Pratinjau", style="Section.TLabelframe")
        preview_box.grid(row=5, column=0, sticky="ew", pady=(10, 0))
        preview_box.columnconfigure(0, weight=1)

        self.preview = tk.Label(
            preview_box,
            text="Belum ada pratinjau",
            bg="#f5f5f5",
            fg="#666666",
            width=42,
            height=12,
            relief="solid",
            borderwidth=1,
        )
        self.preview.grid(row=0, column=0, pady=(0, 8))

        self.info = ttk.Label(preview_box, text="Jenis: -", wraplength=420, justify="center")
        self.info.grid(row=1, column=0, sticky="ew")

        ttk.Button(preview_box, text="Simpan PNG...", command=self.save).grid(row=2, column=0, sticky="ew", pady=(8, 0))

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
        self.icon_label.config(text="Tanpa icon (khusus QR)")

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
            return messagebox.showwarning("Belum lengkap", "Isi deskripsi atau pilih file media terlebih dahulu.")
        barcode_type = self.type.get()
        if barcode_type != "qr" and (self.file or not desc):
            return messagebox.showwarning(
                "Tidak cocok untuk barcode",
                "Barcode hanya mendukung teks/angka (tanpa file media). Hapus file atau pilih QR Code.",
            )
        try:
            if barcode_type != "qr":
                self.image = make_barcode(title, desc, barcode_type, self.background.get())
                payload, kind = desc, barcode_type.upper() if barcode_type != "code128" else "Code 128"
            elif self.file:  # file diprioritaskan daripada teks deskripsi
                self.server = self.server or start_server()
                payload = media_url(self.server, title, self.file)
                kind = "Media (server lokal aktif selama aplikasi terbuka)"
            else:
                payload, kind = make_payload(title, desc)
            if barcode_type == "qr":
                self.image = make_image(title, payload, self.icon, self.background.get())
        except Exception as e:  # mis. teks terlalu panjang untuk QR
            return messagebox.showerror("Gagal membuat kode", f"Kode tidak bisa dibuat.\n\n{e}")
        if barcode_type != "qr" and self.background.get() in ("black", "transparent-white"):
            messagebox.showwarning(
                "Peringatan keterbacaan",
                "Barcode berwarna putih sering tidak terbaca oleh pemindai. Gunakan background putih jika akan di-scan.",
            )
        thumb = self.image.copy()
        thumb.thumbnail((360, 300))
        self.photo = ImageTk.PhotoImage(thumb)
        self.preview.config(image=self.photo, text="", width=0, height=0)
        preview_text = payload if len(payload) <= 140 else payload[:137] + "..."
        self.info.config(text=f"Jenis: {kind}\nIsi: {preview_text}")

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
