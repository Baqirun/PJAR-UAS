import socket
import threading
import json
import os

HOST = "0.0.0.0"
PORT = 5001
BUFFER_SIZE = 4096
UPLOAD_DIR = "./server_storage"

# Pastikan direktori penyimpanan tersedia
os.makedirs(UPLOAD_DIR, exist_ok=True)

def handle_client(client_socket, client_address):
    print(f"[+] Koneksi baru diterima dari {client_address[0]}:{client_address[1]}")
    filepath = None
    try:
        # 1. Baca ukuran header metadata (4 bytes, big-endian)
        header_bytes = client_socket.recv(4)
        if not header_bytes:
            return
        metadata_length = int.from_bytes(header_bytes, byteorder="big")

        # 2. Baca JSON metadata berdasarkan ukuran panjangnya
        metadata_json = client_socket.recv(metadata_length).decode("utf-8")
        metadata = json.loads(metadata_json)

        filename = metadata["filename"]
        filesize = metadata["filesize"]

        # Sanitasi nama file untuk keamanan path transversal
        safe_filename = os.path.basename(filename)
        filepath = os.path.join(UPLOAD_DIR, safe_filename)

        print(f"[*] Menerima file: {safe_filename} ({filesize} bytes) dari {client_address[0]}")

        # 3. Stream data file (Chunking)
        bytes_received = 0
        with open(filepath, "wb") as f:
            while bytes_received < filesize:
                to_read = min(BUFFER_SIZE, filesize - bytes_received)
                chunk = client_socket.recv(to_read)
                if not chunk:
                    raise ConnectionError("Koneksi terputus saat pengiriman data file.")
                f.write(chunk)
                bytes_received += len(chunk)

        # 4. Kirim respon sukses ke client
        response = {"status": "success", "message": f"File {safe_filename} berhasil diunggah."}
        client_socket.sendall(json.dumps(response).encode("utf-8"))
        print(f"[v] Transfer sukses untuk {safe_filename}")

    except Exception as e:
        print(f"[-] Error saat menangani client {client_address[0]}: {e}")
        # Hapus file yang setengah terdownload jika gagal
        if filepath and os.path.exists(filepath):
            try:
                os.remove(filepath)
            except:
                pass
        try:
            response = {"status": "error", "message": str(e)}
            client_socket.sendall(json.dumps(response).encode("utf-8"))
        except:
            pass
    finally:
        client_socket.close()
        print(f"[-] Koneksi dengan {client_address[0]}:{client_address[1]} ditutup.")

def main():
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    # Re-use port untuk menghindari error "Address already in use" saat restart cepat
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    try:
        server_socket.bind((HOST, PORT))
        server_socket.listen(10)
        print(f"[*] Server berjalan dengan aman di {HOST}:{PORT}")
        print(f"[*] Berkas akan disimpan di: {os.path.abspath(UPLOAD_DIR)}")
        print("[*] Menunggu koneksi client...")

        while True:
            client_socket, client_address = server_socket.accept()
            # Buat thread baru untuk setiap client yang masuk
            client_thread = threading.Thread(target=handle_client, args=(client_socket, client_address))
            client_thread.daemon = True
            client_thread.start()

    except KeyboardInterrupt:
        print("\n[*] Menutup server secara aman...")
    finally:
        server_socket.close()

if __name__ == "__main__":
    main()
