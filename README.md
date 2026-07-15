# 🚀 Secure File Transfer TUI (Tugas Akhir Pemrograman Jaringan)

Aplikasi pemindah berkas (*file transfer*) berbasis arsitektur *Client-Server* yang memanfaatkan protokol transport **TCP**. Aplikasi ini dilengkapi dengan antarmuka TUI (Terminal User Interface) modern pada sisi *Client* menggunakan framework `Textual`, serta mendukung koneksi multi-client (*Multi-threaded*) di sisi *Server*.

---

## 🛠️ Prasyarat & Dependensi

Proyek ini dikembangkan menggunakan **Python >= 3.14** dan dikelola menggunakan paket manajer modern **uv**.

### Dependensi Utama:
* `textual` (Untuk membangun antarmuka TUI pada Client)
* `socket` & `threading` (Built-in Python untuk manajemen jaringan dan multi-thread)


1. **Pastikan Anda sudah menginstal `uv`**. Jika belum, instal via terminal/PowerShell:
```bash
   # Windows (PowerShell)
   irm [https://astral.sh/uv/install.ps1](https://astral.sh/uv/install.ps1) | iex
   
   # Linux/macOS
   curl -LsSf [https://astral.sh/uv/install.sh](https://astral.sh/uv/install.sh) | sh

```

2. **Sinkronisasikan lingkungan virtual (`.venv`) dan dependensi**:
Masuk ke direktori proyek `PJAR UAS/`, lalu jalankan perintah berikut untuk menginstal `textual` secara otomatis sesuai dengan `uv.lock`:
```bash
    uv sync
```

## 🚀 Cara Menjalankan Aplikasi

Komunikasi jaringan membutuhkan Server untuk aktif terlebih dahulu sebelum Client mencoba terhubung.

### 1. Jalankan Sisi Server

Buka terminal baru, masuk ke direktori proyek, dan aktifkan Server:

```bash
uv run server.py

```

* Server akan berjalan secara default di `0.0.0.0:5001`.
* Semua berkas yang berhasil diterima akan disimpan secara otomatis di dalam folder `./server_storage/`.

### 2. Jalankan Sisi Client

Buka terminal terpisah, pastikan berada di direktori proyek, lalu aktifkan Client:

```bash
uv run client.py

```

* Antarmuka TUI interaktif akan terbuka di terminal Anda.
* **Isi Parameter Pengiriman:**
* **Server IP:** `127.0.0.1` (jika diuji di komputer yang sama)
* **Server Port:** `5001`
* **Path File:** Jalur lengkap ke file yang ingin dikirim (contoh: `dokumen.txt` atau `D:\tugas\skripsi.pdf`)


* Klik tombol **"Kirim Berkas"**. Progress pengiriman akan bergerak secara *real-time*.

---

## 📂 Struktur Protokol Komunikasi (Framing)

Aplikasi ini menggunakan aturan **Length-Prefixed Framing** di atas stream TCP untuk mencegah menyatunya metadata dan isi file:

1. **Header (4 Byte):** Client mengirimkan panjang karakter JSON metadata dalam bentuk integer *big-endian*.
2. **Metadata (JSON):** Berisi informasi biner nama berkas (`filename`) dan ukuran total berkas (`filesize`).
3. **Payload (Data Streaming):** Isi berkas dikirim bertahap menggunakan teknik chunking sebesar `4096 byte` per siklus hingga selesai.
4. **Acknowledgment:** Server mengirimkan respon balik berupa status sukses/gagal berformat JSON sebelum soket ditutup.
