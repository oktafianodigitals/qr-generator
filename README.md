# QR Code & Barcode Generator (Python)

Aplikasi untuk membuat dan membaca QR code serta barcode, dengan versi **Tkinter** dan **CLI**.

## Fitur
- **QR Code**: teks, link, nomor, gambar, video, audio, dan icon di tengah.
- **Barcode**: Code 128 (maksimal 48 karakter ASCII) dan EAN-13 (12 atau 13 digit).
- **Baca kode**: membaca QR/barcode dari file gambar.
- **Encode / Decode**: Hex, Base64, dan biner.

## Struktur folder
    qrcode_generator/
    ├── qr_gui.py          # versi Tkinter
    ├── qr_cli.py          # versi terminal
    ├── qr_core.py         # logika bersama (wajib satu folder)
    ├── requirements.txt
    └── README.md

## Instalasi
Butuh Python 3 versi terbaru yang masih didukung.

    pip install -r requirements.txt

Linux (untuk versi Tkinter): `sudo apt install python3-tk`

## Versi Tkinter
    python qr_gui.py

**Membuat kode**
1. Isi **Judul**.
2. Isi **Deskripsi**, atau pilih file media (khusus QR, deskripsi diabaikan).
3. Opsional: **Pilih icon tengah** (khusus QR).
4. Pilih **QR Code**, **Code 128**, atau **EAN-13**.
5. Klik **Buat Kode**, lalu **Simpan PNG**.

**Tombol lain**
- **Encode / Decode** Hex, Base64, Biner: mengubah isi Deskripsi (`Ctrl+Z` untuk membatalkan).
- **Baca QR / barcode dari gambar**: hasilnya masuk ke Deskripsi.

## Versi CLI
Mode interaktif:

    python qr_cli.py

Menu: `1` QR, `2` Code 128, `3` EAN-13, `4` Decode, `5` Encode, `6` Baca gambar.

Membuat kode:

    python qr_cli.py -t "Website" -d "google.com" -o web.png
    python qr_cli.py -t "Toko" -d "google.com" -i logo.png
    python qr_cli.py -t "Video" -f video.mp4
    python qr_cli.py -b code128 -t "Barang" -d "BRG-001"
    python qr_cli.py -b ean13 -t "Produk" -d "899999999999"

Encode, decode, dan baca:

    python qr_cli.py --encode base64 -d "Halo"
    python qr_cli.py --encode hex --group 4bytes -d "Fiano-0310"
    python qr_cli.py --decode hex -d "48616c6f"
    python qr_cli.py --decode biner -d "01001000 01101001"
    python qr_cli.py --decode base64 -d "SGFsbw==" -t "Pesan"   # decode lalu buat QR
    python qr_cli.py --read qrcode.png

| Opsi | Arti |
|---|---|
| `-t`, `--title` | Judul |
| `-d`, `--desc` | Teks, link, nomor, atau data encode/decode |
| `-f`, `--file` | File media (tidak bisa bersama `-d`) |
| `-b`, `--type` | `qr` (bawaan), `code128`, `ean13` |
| `-i`, `--icon` | Gambar icon di tengah QR |
| `-o`, `--output` | Nama PNG. Bawaan `qrcode.png` / `barcode.png`, file lama ditimpa |
| `--encode` | Encode isi `-d`: `hex`, `base64`, `biner` |
| `--group` | `none` (bawaan), `4bits`, `5bits`, `6bits`, `byte`, `2bytes`, `3bytes`, `4bytes` |
| `--decode` | Decode isi `-d`: `hex`, `base64`, `biner` |
| `--read` | File gambar berisi QR/barcode |
| `-h`, `--help` | Bantuan |

## Group By
Memisahkan hasil encode dengan spasi. Di Tkinter, pilih **Group by** sebelum klik **Encode**. Untuk mengganti kelompok, tekan `Ctrl+Z` dulu agar teks asli kembali.

| Format | Pilihan yang berlaku (selain None) |
|---|---|
| Biner | Semua |
| Hex (1 karakter = 4 bit) | 4 Bits, Byte, 2/3/4 Bytes |
| Base64 (1 karakter = 6 bit) | 6 Bits, 3 Bytes |

## Catatan
**Hasil scan QR**
- Link membuka halaman (`google.com` menjadi `https://google.com`).
- Nomor telepon (diawali `0` atau `+`) menawarkan panggilan.
- Teks lain menampilkan judul dan isi.

**File media**
- QR hanya berisi alamat server di komputer Anda, bukan filenya.
- HP dan komputer harus di Wi-Fi yang sama, dan program harus tetap berjalan.
- Orang di jaringan yang sama yang memiliki link bisa membuka file tersebut.
- Untuk QR permanen, unggah file ke hosting dan pakai link-nya sebagai deskripsi.

**Icon**: gunakan gambar sederhana (PNG transparan paling rapi) dan tes scan sebelum mencetak.

**Barcode**: judul hanya tercetak di gambar. Nomor EAN-13 resmi untuk barang dagangan didaftarkan lewat GS1.

**Decode**: hanya hasil berupa teks UTF-8. Base64, Hex, dan biner adalah pengkodean, bukan enkripsi.

## Masalah umum
| Masalah | Solusi |
|---|---|
| `No module named ...` | `pip install -r requirements.txt` |
| `No module named tkinter` | Pasang `python3-tk` atau pakai CLI |
| HP tidak bisa membuka media | Izinkan Python di firewall (jaringan privat), matikan VPN |
| Kode tidak terbaca | Perbesar gambar, sisakan tepi putih, persingkat isi, atau lepas icon |
| Jendela Tkinter terlalu tinggi | Gunakan layar lebih besar atau versi CLI |
