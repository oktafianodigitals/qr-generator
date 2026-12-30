"""QR Code Generator versi Tkinter. Jalankan: python qr_gui.py"""
import os
import tkinter as tk
from tkinter import filedialog, messagebox

from PIL import ImageTk

from qr_core import make_image, make_payload, media_url, start_server


class App:
    def __init__(self, root):
        self.root, self.file, self.image, self.server = root, None, None, None
        root.title("QR Code Generator")
        root.resizable(False, False)
        frame = tk.Frame(root, padx=16, pady=16)
        frame.pack()

        tk.Label(frame, text="Judul").pack(anchor="w")
        self.title = tk.Entry(frame, width=50)
        self.title.pack(fill="x")
        tk.Label(frame, text="Deskripsi (teks / link / nomor)").pack(anchor="w", pady=(8, 0))
        self.desc = tk.Text(frame, width=50, height=4)
        self.desc.pack()

        tk.Button(frame, text="Pilih gambar / video / audio",
                  command=self.pick).pack(fill="x", pady=(8, 0))
        self.file_label = tk.Label(frame, text="Belum ada file", fg="gray")
        self.file_label.pack()
        tk.Button(frame, text="Hapus file", command=self.clear_file).pack()

        tk.Button(frame, text="Buat QR Code", command=self.generate).pack(fill="x", pady=8)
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

    def generate(self):
        title = self.title.get().strip()
        desc = self.desc.get("1.0", "end").strip()
        if not title or not (desc or self.file):
            return messagebox.showwarning("Belum lengkap", "Isi judul, lalu deskripsi atau pilih file.")
        try:
            if self.file:  # file diprioritaskan daripada teks deskripsi
                self.server = self.server or start_server()
                payload = media_url(self.server, title, self.file)
                kind = "Media (aktif selama aplikasi terbuka)"
            else:
                payload, kind = make_payload(title, desc)
            self.image = make_image(title, payload)
        except Exception as e:  # mis. teks terlalu panjang untuk QR
            return messagebox.showerror("Gagal", f"QR tidak bisa dibuat (teks terlalu panjang?)\n{e}")
        thumb = self.image.copy()
        thumb.thumbnail((300, 320))
        self.photo = ImageTk.PhotoImage(thumb)
        self.preview.config(image=self.photo)
        self.info.config(text=f"Jenis: {kind}\n{payload[:120]}")

    def save(self):
        if not self.image:
            return messagebox.showinfo("Info", "Buat QR code terlebih dahulu.")
        path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png")])
        if path:
            self.image.save(path)


if __name__ == "__main__":
    window = tk.Tk()
    App(window)
    window.mainloop()
