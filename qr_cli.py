"""QR Code Generator versi CLI.

Interaktif : python qr_cli.py
Argumen    : python qr_cli.py -t "Judul" -d "google.com" -o hasil.png
Media      : python qr_cli.py -t "Judul" -f video.mp4
"""
import argparse
import os
import sys
import time

import qrcode

from qr_core import make_image, make_payload, media_url, start_server


def main():
    parser = argparse.ArgumentParser(description="QR Code Generator")
    parser.add_argument("-t", "--title", help="judul")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("-d", "--desc", help="teks, link, atau nomor")
    group.add_argument("-f", "--file", help="file gambar, video, atau audio")
    parser.add_argument("-o", "--output", default="qrcode.png", help="nama file PNG")
    args = parser.parse_args()

    title = (args.title or input("Judul: ")).strip()
    desc, path = (args.desc or "").strip(), args.file
    if not desc and not path:
        desc = input("Deskripsi (teks/link/nomor, atau path file media): ").strip()
        unquoted = desc.strip("\"'")  # path hasil drag & drop sering berkutip
        if os.path.isfile(unquoted):
            desc, path = "", unquoted
    if not title or not (desc or path):
        sys.exit("Judul dan deskripsi/file wajib diisi.")
    if path and not os.path.isfile(path):
        sys.exit(f"File tidak ditemukan: {path}")

    server = None
    if path:
        server = start_server()
        payload, kind = media_url(server, title, path), "Media"
    else:
        payload, kind = make_payload(title, desc)

    try:
        make_image(title, payload).save(args.output)
        qr = qrcode.QRCode(border=2)
        qr.add_data(payload)
        qr.print_ascii(invert=True)  # untuk terminal berlatar gelap
    except UnicodeEncodeError:
        print("(Terminal tidak bisa menampilkan QR, buka file PNG-nya.)")
    except Exception as e:
        sys.exit(f"Gagal membuat QR (teks terlalu panjang?): {e}")

    print(f"Jenis    : {kind}\nIsi      : {payload[:120]}\nTersimpan: {os.path.abspath(args.output)}")

    if server:
        print("Server media aktif. Tekan Ctrl+C untuk berhenti.")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            server.shutdown()


if __name__ == "__main__":
    main()
