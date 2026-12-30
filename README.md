# QR Code & Barcode Generator (Python)

Membuat **QR code** atau **barcode** dari judul dan deskripsi, lewat jendela Tkinter atau terminal.

## Fitur
| Jenis | Isi yang didukung | Batasan |
|---|---|---|
| QR Code | Teks, link, nomor, gambar, video, audio | Media lewat server lokal |
| Code 128 | Teks ASCII, angka, link pendek | Maksimal 48 karakter |
| EAN-13 | Kode produk | 12 atau 13 digit |

## Struktur folder
    qrcode_generator/
    ├── qr_gui.py          # versi Tkinter
    ├── qr_cli.py          # versi terminal
    ├── qr_core.py         # logika bersama (wajib satu folder)
    ├── requirements.txt
    └── README.md

## Instalasi
Butuh Python 3.8 atau lebih baru.

    pip install -r requirements.txt

Linux (untuk versi Tkinter): `sudo apt install python3-tk`

## Versi Tkinter
    python qr_gui.py

1. Isi **Judul**.
2. Isi **Deskripsi**, atau klik **Pilih gambar / video / audio** (hanya QR). Jika file dipilih, deskripsi diabaikan.
3. Pilih **QR Code**, **Code 128**, atau **EAN-13**.
4. Klik **Buat Kode**, lalu **Simpan PNG**.

## Versi CLI
Mode interaktif (akan ditanya jenis, judul, dan isi):

    python qr_cli.py

Dengan argumen:

    python qr_cli.py -t "Website" -d "google.com" -o web.png
    python qr_cli.py -t "Kontak" -d "081234567890"
    python qr_cli.py -t "Video" -f video.mp4
    python qr_cli.py -b code128 -t "Barang" -d "BRG-001"
    python qr_cli.py -b ean13 -t "Produk" -d "899999999999"

| Opsi | Arti |
|---|---|
| `-t`, `--title` | Judul |
| `-d`, `--desc` | Teks, link, atau nomor |
| `-f`, `--file` | File media, hanya QR (tidak bisa bersama `-d`) |
| `-b`, `--type` | `qr` (bawaan), `code128`, `ean13` |
| `-o`, `--output` | Nama file PNG. Bawaan `qrcode.png` atau `barcode.png`, file lama ditimpa |
| `-h`, `--help` | Bantuan |

QR juga ditampilkan di terminal. Barcode hanya disimpan sebagai PNG.

## Hasil saat di-scan
**QR Code**
- Link: membuka link (`google.com` otomatis menjadi `https://google.com`).
- Nomor telepon (diawali `0` atau `+`): menawarkan panggilan.
- Teks atau angka lain: menampilkan judul dan isi.
- File media: membuka halaman berisi judul dan media.

**Barcode**
- Menampilkan isi apa adanya. Judul hanya tercetak di gambar, tidak tersimpan di kode.
- Kamera bawaan sebagian HP tidak membaca barcode. Gunakan aplikasi pemindai barcode.
- EAN-13: digit ke-13 (digit cek) dihitung otomatis. Nomor resmi untuk barang dagangan didaftarkan lewat GS1.

## Batasan file media
QR tidak menyimpan file, hanya alamatnya di server pada komputer Anda.

- HP dan komputer harus di Wi-Fi yang sama.
- QR hanya berfungsi selama program berjalan (CLI: `Ctrl+C` untuk berhenti). Setelah dijalankan ulang, buat QR baru.
- Orang di jaringan yang sama yang memiliki link bisa membuka file tersebut.
- Format paling aman: JPG, PNG, MP4, MP3.
- Untuk QR permanen, unggah file ke hosting (mis. Google Drive) dan pakai link-nya sebagai deskripsi.

## Masalah umum
| Masalah | Solusi |
|---|---|
| `No module named ...` | Jalankan `pip install -r requirements.txt` |
| `No module named tkinter` | Pasang `python3-tk`, atau pakai versi CLI |
| HP tidak bisa membuka media | Izinkan Python di firewall (jaringan privat), matikan VPN |
| QR di terminal sulit di-scan | Gunakan file PNG |
| Barcode tidak terbaca | Perbesar cetakan, sisakan tepi putih, persingkat isi |
