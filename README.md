# QR Code Generator (Python)

Membuat QR code dari **judul** dan **deskripsi** (teks, link, nomor, gambar, video, audio).

## Isi folder
| File | Fungsi |
|---|---|
| `qr_gui.py` | Versi Tkinter (jendela) |
| `qr_cli.py` | Versi terminal |
| `qr_core.py` | Logika bersama, wajib satu folder dengan keduanya |
| `requirements.txt` | Daftar pustaka |

## Instalasi
Butuh Python 3.8 atau lebih baru.

    pip install -r requirements.txt

Linux (untuk versi Tkinter): `sudo apt install python3-tk`

## Versi Tkinter

    python qr_gui.py

1. Isi **Judul**.
2. Isi **Deskripsi**, atau klik **Pilih gambar / video / audio**. Jika file dipilih, teks deskripsi diabaikan.
3. Klik **Buat QR Code**, lalu **Simpan PNG**.

## Versi CLI

    python qr_cli.py                                   # interaktif
    python qr_cli.py -t "Website" -d "google.com" -o web.png
    python qr_cli.py -t "Kontak" -d "081234567890"
    python qr_cli.py -t "Video" -f video.mp4

| Opsi | Arti |
|---|---|
| `-t` | Judul |
| `-d` | Teks, link, atau nomor |
| `-f` | File media (tidak bisa dipakai bersama `-d`) |
| `-o` | Nama file PNG (bawaan `qrcode.png`, file lama ditimpa) |

## Hasil saat di-scan
- **Link**: membuka link.
- **Nomor telepon** (diawali `0` atau `+`): menawarkan panggilan.
- **Teks/angka lain**: menampilkan judul dan isinya.
- **File media**: membuka halaman berisi judul dan media.

## Batasan file media
QR tidak bisa menyimpan file media, hanya alamatnya di server pada komputer Anda.

- HP dan komputer harus di Wi-Fi yang sama.
- QR hanya berfungsi selama program berjalan (CLI: `Ctrl+C` untuk berhenti).
- Orang di jaringan yang sama yang memiliki link bisa membuka file tersebut.
- Format yang bisa diputar tergantung HP (MP4, MP3, JPG, PNG paling aman).
- Untuk QR permanen, unggah file ke hosting (mis. Google Drive) dan pakai link-nya sebagai deskripsi.

## Masalah umum
- **HP tidak bisa membuka media**: izinkan Python di firewall (jaringan privat) dan matikan VPN.
- **`No module named qrcode`**: jalankan ulang perintah instalasi.
- **QR di terminal sulit di-scan**: gunakan file PNG.
