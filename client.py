import socket
import json
from pathlib import Path
from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Input, Button, Label, ProgressBar, Log
from textual.containers import Vertical, Horizontal
from textual import work

class FileTransferClient(App):
    TITLE = "🚀 Secure File Transfer CLI Client"
    SUB_TITLE = "Tugas Akhir Pemrograman Jaringan"

    CSS = """
    Screen {
        background: #1e1e2e;
    }
    Vertical {
        margin: 1 2;
        padding: 1;
        background: #252538;
        border: round #89b4fa;
    }
    Horizontal {
        height: auto;
        margin-bottom: 1;
    }
    Label {
        color: #cdd6f4;
        text-style: bold;
        align: left middle;
    }
    Input {
        background: #313244;
        color: #cdd6f4;
        border: tall #45475a;
        width: 1fr;
    }
    Input:focus {
        border: tall #89b4fa;
    }
    Button {
        background: #89b4fa;
        color: #11111b;
        margin: 1;
        width: 100%;
    }
    Button:hover {
        background: #b4befe;
    }
    ProgressBar {
        width: 1fr;
        margin-top: 1;
    }
    Log {
        background: #11111b;
        border: solid #45475a;
        min-height: 8;
        margin-top: 1;
    }
    """

    def compose(self) -> ComposeResult:
        yield Header()
        with Vertical():
            with Horizontal():
                yield Label("Server IP:   ", id="lbl_ip")
                yield Input(value="127.0.0.1", placeholder="Masukkan IP Server", id="server_ip")
            with Horizontal():
                yield Label("Server Port: ", id="lbl_port")
                yield Input(value="5001", placeholder="Port", id="server_port")
            with Horizontal():
                yield Label("Path File:   ", id="lbl_path")
                yield Input(placeholder="Contoh: /path/ke/file.pdf atau dokumen.txt", id="file_path")

            yield Button("Kirim Berkas", id="btn_send")
            yield Label("Progress Pengiriman:", id="lbl_progress")
            yield ProgressBar(total=100, show_percentage=True, id="progress_bar")
            yield Log(id="log_box")
        yield Footer()

    def on_mount(self) -> None:
        self.log_box = self.query_one("#log_box", Log)
        self.progress_bar = self.query_one("#progress_bar", ProgressBar)
        self.log_box.write_line("[*] Aplikasi siap. Isi parameter dan klik 'Kirim Berkas'.")

    @work(exclusive=True, thread=True)
    def send_file_worker(self, server_ip: str, port: int, filestr: str) -> None:
        file = Path(filestr.strip('"'))

        # Validasi lokal berkas sebelum membuka koneksi jaringan
        if not file.exists():
            self.call_from_thread(self.log_box.write_line, f"[!] Gagal: File '{file}' tidak ditemukan.")
            return

        filesize = file.stat().st_size

        self.call_from_thread(self.log_box.write_line, f"[*] Menghubungkan ke {server_ip}:{port}...")

        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        # Set timeout untuk mencegah pembekuan soket jika server tidak merespon
        client_socket.settimeout(10.0)

        try:
            client_socket.connect((server_ip, port))
            self.call_from_thread(self.log_box.write_line, "[+] Terhubung dengan Server!")

            # 1. Siapkan Metadata
            metadata = {"filename": file.name, "filesize": filesize}
            metadata_json = json.dumps(metadata).encode("utf-8")

            # 2. Kirim Panjang Metadata (4 byte, big-endian)
            header = len(metadata_json).to_bytes(4, byteorder="big")
            client_socket.sendall(header)

            # 3. Kirim Isi Metadata JSON
            client_socket.sendall(metadata_json)
            self.call_from_thread(self.log_box.write_line, f"[*] Metadata terkirim. Memulai streaming data ({filesize} bytes)...")

            # 4. Stream Isi Berkas dengan Buffer
            bytes_sent = 0
            buffer_size = 4096

            # Reset progress bar di UI
            self.progress_bar.progress = 0

            with open(file, "rb") as f:
                while bytes_sent < filesize:
                    chunk = f.read(buffer_size)
                    if not chunk:
                        break
                    client_socket.sendall(chunk)
                    bytes_sent += len(chunk)

                    # Update progress bar secara dinamis
                    percentage = (bytes_sent / filesize) * 100
                    self.progress_bar.progress = percentage

            self.call_from_thread(self.log_box.write_line, "[*] Seluruh data byte terkirim. Menunggu konfirmasi dari server...")

            # 5. Terima Status Akhir dari Server
            response_bytes = client_socket.recv(4096)
            if response_bytes:
                response = json.loads(response_bytes.decode("utf-8"))
                if response.get("status") == "success":
                    self.call_from_thread(self.log_box.write_line, f"[v] Sukses: {response.get('message')}")
                else:
                    self.call_from_thread(self.log_box.write_line, f"[!] Gagal Server: {response.get('message')}")
            else:
                self.call_from_thread(self.log_box.write_line, "[!] Gagal: Tidak ada respon konfirmasi dari server.")

        except socket.timeout:
            self.call_from_thread(self.log_box.write_line, "[!] Batas waktu habis (Timeout)! Koneksi jaringan lambat/putus.")
        except ConnectionRefusedError:
            self.call_from_thread(self.log_box.write_line, "[!] Koneksi Ditolak! Pastikan server sudah aktif dan port benar.")
        except Exception as e:
            self.call_from_thread(self.log_box.write_line, f"[!] Kesalahan Jaringan: {e}")
        finally:
            client_socket.close()
            self.call_from_thread(self.log_box.write_line, "[*] Sesi koneksi ditutup.")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn_send":
            server_ip = self.query_one("#server_ip", Input).value.strip()
            server_port_str = self.query_one("#server_port", Input).value.strip()
            file_path = self.query_one("#file_path", Input).value.strip()

            if not server_ip or not server_port_str or not file_path:
                self.log_box.write_line("[!] Mohon isi semua parameter input.")
                return

            try:
                port = int(server_port_str)
            except ValueError:
                self.log_box.write_line("[!] Format Port harus berupa angka numerik.")
                return

            # Jalankan background worker agar UI Textual tetap interaktif dan tidak hang
            self.send_file_worker(server_ip, port, file_path)

if __name__ == "__main__":
    app = FileTransferClient()
    app.run()
