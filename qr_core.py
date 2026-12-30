"""Logika bersama untuk qr_gui.py dan qr_cli.py."""
import html
import mimetypes
import os
import re
import secrets
import shutil
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import barcode
import qrcode
from barcode.writer import ImageWriter
from PIL import Image, ImageDraw, ImageFont

MEDIA = {}  # token -> (judul, path file). Hanya file yang dipilih yang bisa diakses.


class MediaHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parts = self.path.strip("/").split("/")
        if len(parts) != 2 or parts[0] not in ("view", "file") or parts[1] not in MEDIA:
            return self.send_error(404)
        title, path = MEDIA[parts[1]]
        if not os.path.isfile(path):
            return self.send_error(404)
        mime = mimetypes.guess_type(path)[0] or "application/octet-stream"
        if parts[0] == "view":
            self.send_page(title, parts[1], mime)
        else:
            self.send_media(path, mime)

    def send_page(self, title, token, mime):
        src = f"/file/{token}"
        kind = mime.split("/")[0]
        tag = {
            "image": f'<img src="{src}">',
            "video": f'<video src="{src}" controls playsinline></video>',
            "audio": f'<audio src="{src}" controls></audio>',
        }.get(kind, f'<a href="{src}">Unduh file</a>')
        body = (
            '<!doctype html><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            "<style>body{font-family:sans-serif;text-align:center;padding:16px}"
            "img,video,audio{max-width:100%}</style>"
            f"<h2>{html.escape(title)}</h2>{tag}"
        ).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_media(self, path, mime):
        """Kirim file, mendukung Range agar video/audio bisa diputar di iPhone."""
        size = os.path.getsize(path)
        start, end, status = 0, size - 1, 200
        match = re.match(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        if match and any(match.groups()):
            a, b = match.groups()
            if a:
                start = int(a)
                end = min(int(b), size - 1) if b else size - 1
            else:
                start = max(size - int(b), 0)
            if start > end:
                return self.send_error(416)
            status = 206
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        try:
            with open(path, "rb") as f:
                f.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = f.read(min(65536, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass  # HP menutup koneksi, hal biasa saat memutar video

    def log_message(self, *args):
        pass


def local_ip():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("8.8.8.8", 80))  # tidak mengirim data
            return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"


def make_payload(title, desc):
    """Tentukan isi QR berdasarkan jenis deskripsi."""
    if re.match(r"^(https?://|mailto:|tel:)\S+$", desc, re.I):
        return desc, "Link"
    if re.match(r"^(www\.)?[\w-]+(\.[\w-]+)*\.[a-z]{2,}(/\S*)?$", desc, re.I):
        return "https://" + desc, "Link"
    digits = re.sub(r"[\s\-().]", "", desc)
    if re.match(r"^(\+\d{8,15}|0\d{8,14})$", digits):
        return "tel:" + digits, "Nomor telepon"
    return f"{title}\n{desc}", "Teks / angka"


def make_image(title, payload):
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,
                       box_size=10, border=4)
    qr.add_data(payload)
    qr.make(fit=True)
    code = qr.make_image(fill_color="black", back_color="white").get_image().convert("RGB")
    return add_title(code, title)


def make_barcode(title, data, kind="code128"):
    """Barcode 1D. code128: teks pendek/angka/link; ean13: kode produk."""
    if kind == "ean13":
        if not re.fullmatch(r"[0-9]{12,13}", data):
            raise ValueError("EAN-13 harus 12 atau 13 digit angka.")
    elif not (data.isascii() and data.isprintable() and len(data) <= 48):
        raise ValueError("Code 128 maksimal 48 karakter, satu baris, tanpa emoji/aksen. "
                         "Gunakan QR untuk isi yang lebih panjang.")
    code = barcode.get(kind, data, writer=ImageWriter())
    if len(data) == 13 and kind == "ean13" and code.get_fullcode() != data:
        raise ValueError(f"Digit cek salah. Seharusnya: {code.get_fullcode()}")
    image = code.render({"module_width": 0.3, "module_height": 18, "quiet_zone": 6.5})
    return add_title(image.convert("RGB"), title)


def add_title(code, title):
    font = ImageFont.load_default()
    for name in ("arial.ttf", "DejaVuSans.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf"):
        try:
            font = ImageFont.truetype(name, 28)
            break
        except OSError:
            continue

    # Bungkus judul panjang menjadi beberapa baris
    draw = ImageDraw.Draw(code)
    lines, line = [], ""
    for char in title:
        if line and draw.textlength(line + char, font=font) > code.width - 40:
            cut = line.rfind(" ")
            if cut > 0:
                lines.append(line[:cut])
                line = line[cut + 1:]
            else:
                lines.append(line)
                line = ""
        line += char
    lines.append(line)

    top = 20 + 36 * len(lines)
    result = Image.new("RGB", (code.width, code.height + top), "white")
    result.paste(code, (0, top))
    draw = ImageDraw.Draw(result)
    for i, text in enumerate(lines):
        x = (result.width - draw.textlength(text, font=font)) / 2
        draw.text((x, 20 + 36 * i), text, font=font, fill="black")
    return result


def start_server():
    server = ThreadingHTTPServer(("0.0.0.0", 0), MediaHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def media_url(server, title, path):
    token = secrets.token_urlsafe(8)
    MEDIA[token] = (title, path)
    return f"http://{local_ip()}:{server.server_port}/view/{token}"
