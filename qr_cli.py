"""QR Code Generator versi CLI.

Interaktif : python qr_cli.py
Argumen    : python qr_cli.py -t "Judul" -d "google.com" -o hasil.png
Barcode    : python qr_cli.py -b code128 -t "Barang" -d "BRG-001"
Media      : python qr_cli.py -t "Judul" -f video.mp4
"""
import argparse
import os
import sys
import time

import qrcode

from qr_core import GROUPS, decode_text, encode_text, read_code, make_barcode, make_image, make_payload, media_url, start_server


GROUP_KEYS = {name.replace(" ", "").lower(): name for name in GROUPS}


def show_encode(text, fmt, group):
    try:
        print(encode_text(text, fmt, GROUP_KEYS[group]))
    except ValueError as e:
        sys.exit(str(e))


def show_read(path):
    try:
        for kind, text in read_code(path):
            print(f"[{kind}] {text}")
    except Exception as e:
        sys.exit(f"Gagal membaca: {e}")


def main():
    parser = argparse.ArgumentParser(description="QR Code Generator")
    parser.add_argument("-t", "--title", help="judul (opsional)")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("-d", "--desc", help="teks, link, atau nomor")
    group.add_argument("-f", "--file", help="file gambar, video, atau audio")
    parser.add_argument("-b", "--type", choices=["qr", "code128", "ean13"], help="jenis kode")
    parser.add_argument("-i", "--icon", help="gambar icon di tengah QR")
    parser.add_argument("--decode", choices=["hex", "base64", "biner"],
                        help="decode isi -d (tambahkan -t, -b, atau -o untuk sekaligus membuat kode)")
    parser.add_argument("--encode", choices=["hex", "base64", "biner"], help="encode isi -d")
    parser.add_argument("--group", choices=list(GROUP_KEYS), default="none",
                        help="pengelompokan hasil --encode")
    parser.add_argument("--read", metavar="GAMBAR", help="baca QR/barcode dari gambar")
    colors = parser.add_mutually_exclusive_group()
    for flag, value, text in (("--bg-w", "white", "background putih (bawaan)"),
                              ("--bg-b", "black", "background hitam"),
                              ("--bg-t", "transparent", "sama dengan --bg-t-b"),
                              ("--bg-t-b", "transparent", "latar transparan, kode hitam"),
                              ("--bg-t-w", "transparent-white", "latar transparan, kode putih")):
        colors.add_argument(flag, dest="bg", action="store_const", const=value, help=text)
    parser.add_argument("-o", "--output", help="nama file PNG")
    args = parser.parse_args()

    if args.read:
        show_read(args.read)
        return
    if args.encode:
        if args.desc is None:
            sys.exit("--encode membutuhkan -d.")
        show_encode(args.desc, args.encode, args.group)
        return

    if args.decode:
        if args.desc is None:
            sys.exit("--decode membutuhkan -d.")
        try:
            args.desc = decode_text(args.desc, args.decode)
        except ValueError as e:
            sys.exit(str(e))
        print(f"Hasil decode:\n{args.desc}")
        if args.title is None and args.output is None and args.type is None:
            return

    kind_code = args.type or "qr"
    interactive = all(v is None for v in (args.title, args.type, args.desc, args.file))
    if interactive:
        choice = input("Jenis: 1=QR, 2=Code 128, 3=EAN-13, 4=Decode, 5=Encode, 6=Baca gambar [1]: ").strip()
        if choice == "5":
            fmt = input("Format: 1=Hex, 2=Base64, 3=Biner: ").strip()
            fmt = {"1": "hex", "2": "base64", "3": "biner"}.get(fmt)
            if not fmt:
                sys.exit("Pilihan tidak dikenal.")
            for number, name in enumerate(GROUPS, 1):
                print(f"  {number}. {name}")
            pick = input("Group by [1]: ").strip() or "1"
            keys = list(GROUP_KEYS)
            if pick not in [str(n) for n in range(1, len(keys) + 1)]:
                sys.exit("Pilihan tidak dikenal.")
            show_encode(input("Teks: "), fmt, keys[int(pick) - 1])
            return
        if choice == "6":
            show_read(input("Path gambar: ").strip().strip("\"'"))
            return
        if choice == "4":
            fmt = input("Format: 1=Hex, 2=Base64, 3=Biner: ").strip()
            fmt = {"1": "hex", "2": "base64", "3": "biner"}.get(fmt)
            if not fmt:
                sys.exit("Pilihan tidak dikenal.")
            try:
                print("Hasil decode:\n" + decode_text(input("Data: "), fmt))
            except ValueError as e:
                sys.exit(str(e))
            return
        kind_code = {"2": "code128", "3": "ean13"}.get(choice, "qr")
    output = args.output or ("qrcode.png" if kind_code == "qr" else "barcode.png")

    title = args.title or ""
    if interactive:
        title = input("Judul (opsional, Enter untuk lewati): ")
    title = title.strip()
    desc, path = (args.desc or "").strip(), args.file
    if not desc and not path:
        desc = input("Deskripsi (teks/link/nomor, atau path file media): ").strip()
        unquoted = desc.strip("\"'")  # path hasil drag & drop sering berkutip
        if os.path.isfile(unquoted):
            desc, path = "", unquoted
    if not (desc or path):
        sys.exit("Deskripsi atau file wajib diisi.")
    if path and not os.path.isfile(path):
        sys.exit(f"File tidak ditemukan: {path}")

    icon = args.icon
    if icon is None and interactive and kind_code == "qr":
        icon = input("Path icon tengah (Enter jika tanpa icon): ").strip().strip("\"'") or None
    if icon and kind_code != "qr":
        sys.exit("Icon hanya untuk QR Code.")
    if icon and not os.path.isfile(icon):
        sys.exit(f"Icon tidak ditemukan: {icon}")

    background = args.bg or "white"
    if interactive and not args.bg:
        pick = input("Background: 1=Putih, 2=Hitam, 3=Transparan-hitam, 4=Transparan-putih [1]: ").strip()
        background = {"2": "black", "3": "transparent", "4": "transparent-white"}.get(pick, "white")

    if kind_code != "qr" and background in ("black", "transparent-white"):
        print("Peringatan: Barcode berwarna putih sering tidak terbaca pemindai. Pakai putih jika akan di-scan.")

    if kind_code != "qr":
        if path:
            sys.exit("Barcode tidak mendukung file media, gunakan QR.")
        try:
            make_barcode(title, desc, kind_code, background).save(output)
        except ValueError as e:
            sys.exit(str(e))
        print(f"Jenis    : {kind_code}\nIsi      : {desc}\nTersimpan: {os.path.abspath(output)}")
        return

    server = None
    if path:
        server = start_server()
        payload, kind = media_url(server, title, path), "Media"
    else:
        payload, kind = make_payload(title, desc)

    try:
        make_image(title, payload, icon, background).save(output)
        qr = qrcode.QRCode(border=2)
        qr.add_data(payload)
        qr.print_ascii(invert=True)  # untuk terminal berlatar gelap
    except UnicodeEncodeError:
        print("(Terminal tidak bisa menampilkan QR, buka file PNG-nya.)")
    except Exception as e:
        sys.exit(f"Gagal membuat QR (teks terlalu panjang atau icon tidak valid?): {e}")

    print(f"Jenis    : {kind}\nIsi      : {payload[:120]}\nTersimpan: {os.path.abspath(output)}")

    if server:
        print("Server media aktif. Tekan Ctrl+C untuk berhenti.")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            server.shutdown()


if __name__ == "__main__":
    main()
