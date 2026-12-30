"""Logika bersama untuk qr_gui.py dan qr_cli.py."""
import base64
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
import zxingcpp
from barcode.writer import ImageWriter
from PIL import Image, ImageDraw, ImageFont, ImageOps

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
            f"{'<h2>' + html.escape(title) + '</h2>' if title else ''}{tag}"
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


def decode_text(data, fmt):
    """Ubah hex / base64 / biner menjadi teks UTF-8."""
    if fmt == "hex":
        clean = re.sub(r"0x|\\x|[\s:,-]", "", data, flags=re.I)
        if not re.fullmatch(r"(?:[0-9a-fA-F]{2})+", clean):
            raise ValueError("Hex tidak valid (harus 0-9/A-F, jumlah genap).")
        raw = bytes.fromhex(clean)
    elif fmt == "base64":
        clean = re.sub(r"\s", "", re.sub(r"^data:[^,]*;base64,", "", data.strip()))
        clean = clean.replace("-", "+").replace("_", "/").rstrip("=")
        if not re.fullmatch(r"[A-Za-z0-9+/]+", clean) or len(clean) % 4 == 1:
            raise ValueError("Base64 tidak valid.")
        raw = base64.b64decode(clean + "=" * (-len(clean) % 4))
    else:  # biner
        clean = re.sub(r"[\s,]", "", data)
        if not re.fullmatch(r"(?:[01]{8})+", clean):
            raise ValueError("Biner tidak valid (hanya 0/1, kelipatan 8 bit).")
        raw = int(clean, 2).to_bytes(len(clean) // 8, "big")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = None
    if text is None or any(not ch.isprintable() and ch not in "\r\n\t" for ch in text):
        raise ValueError("Hasil decode bukan teks (kemungkinan data file/biner).")
    return text


# nama pilihan -> jumlah bit per kelompok
GROUPS = {"None": 0, "4 Bits": 4, "5 Bits": 5, "6 Bits": 6, "Byte": 8,
          "2 Bytes": 16, "3 Bytes": 24, "4 Bytes": 32}


def encode_text(text, fmt, group="None"):
    """Ubah teks menjadi hex / base64 / biner, dikelompokkan sesuai group."""
    raw = text.encode("utf-8")
    if fmt == "hex":
        result, per_char = raw.hex(), 4
    elif fmt == "base64":
        result, per_char = base64.b64encode(raw).decode(), 6
    else:
        result, per_char = "".join(f"{byte:08b}" for byte in raw), 1
    bits = GROUPS[group]
    if not bits:
        return result
    if bits % per_char:
        valid = ", ".join(name for name, b in GROUPS.items() if b % per_char == 0)
        raise ValueError(f"Group '{group}' tidak cocok untuk {fmt}. Pilihan: {valid}.")
    size = bits // per_char
    return " ".join(result[i:i + size] for i in range(0, len(result), size))


def read_code(path):
    """Baca semua QR / barcode pada file gambar."""
    with Image.open(path) as image:
        # bagian transparan dianggap putih agar tetap bisa dibaca
        rgba = image.convert("RGBA")
        # coba latar putih dulu, lalu hitam (untuk kode putih transparan)
        for color in ("white", "black"):
            base = Image.new("RGBA", rgba.size, color)
            results = zxingcpp.read_barcodes(Image.alpha_composite(base, rgba).convert("RGB"))
            if results:
                break
    if not results:
        raise ValueError("Tidak ada QR/barcode yang terbaca pada gambar.")
    # buang karakter kontrol agar aman ditampilkan di terminal
    return [(str(r.format), "".join(ch for ch in r.text if ch.isprintable() or ch in "\n\t"))
            for r in results]


def make_payload(title, desc):
    """Tentukan isi QR berdasarkan jenis deskripsi."""
    if re.match(r"^(https?://|mailto:|tel:)\S+$", desc, re.I):
        return desc, "Link"
    if re.match(r"^(www\.)?[\w-]+(\.[\w-]+)*\.[a-z]{2,}(/\S*)?$", desc, re.I):
        return "https://" + desc, "Link"
    digits = re.sub(r"[\s\-().]", "", desc)
    if re.match(r"^(\+\d{8,15}|0\d{8,14})$", digits):
        return "tel:" + digits, "Nomor telepon"
    return (f"{title}\n{desc}" if title else desc), "Teks / angka"


def font_file():
    """Urutan: fonts/custom.ttf, fonts/thin_pixel-7.ttf, lalu VT323."""
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
    for name in ("custom.ttf", "thin_pixel-7.ttf"):
        path = os.path.join(folder, name)
        if os.path.isfile(path):
            return path
    return os.path.join(folder, "VT323-Regular.ttf")


def set_background(image, background):
    """Gambar awal hitam di atas putih -> white / black / transparent."""
    gray = image.convert("L")
    if background == "black":  # warna dibalik: kode putih, latar hitam
        return ImageOps.invert(gray).convert("RGBA")
    if background in ("transparent", "transparent-white"):  # latar tembus pandang
        ink = 255 if background == "transparent-white" else 0  # warna kode
        result = Image.new("RGBA", gray.size, (ink, ink, ink, 0))
        result.putalpha(ImageOps.invert(gray))
        return result
    return image.convert("RGBA")


def add_icon(image, path, width, top, background):
    """Tempel icon di tengah QR, di atas kotak sewarna background."""
    box = int(width * 0.22)
    inner = int(box * 0.85)
    with Image.open(path) as source:
        icon = ImageOps.contain(source.convert("RGBA"), (inner, inner))
    start = (width - box) // 2
    fill = {"white": (255, 255, 255, 255), "black": (0, 0, 0, 255)}.get(background, (0, 0, 0, 0))
    image.paste(fill, (start, top + start, start + box, top + start + box))
    position = ((width - icon.width) // 2, top + (width - icon.height) // 2)
    image.alpha_composite(icon, position)


def make_image(title, payload, icon=None, background="white"):
    qr = qrcode.QRCode(version=4 if icon else None, error_correction=(qrcode.constants.ERROR_CORRECT_H if icon
                                         else qrcode.constants.ERROR_CORRECT_M),
                       box_size=10, border=4)
    qr.add_data(payload)
    qr.make(fit=True)
    code = qr.make_image(fill_color="black", back_color="white").get_image().convert("RGB")
    result = set_background(add_title(code, title), background)
    if icon:
        add_icon(result, icon, code.width, result.height - code.height, background)
    return result


def make_barcode(title, data, kind="code128", background="white"):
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
    image = code.render({"module_width": 0.3, "module_height": 18, "quiet_zone": 6.5,
                         "font_path": font_file(), "font_size": 14, "text_distance": 6})
    return set_background(add_title(image.convert("RGB"), title), background)


def add_title(code, title):
    if not title:
        return code  # tanpa judul: gambar kode saja

    font = ImageFont.truetype(font_file(), 40)

    # Bungkus judul panjang menjadi beberapa baris
    draw = ImageDraw.Draw(code)
    draw.fontmode = "1"  # tanpa anti-alias agar piksel tajam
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
    draw.fontmode = "1"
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
