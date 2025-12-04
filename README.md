# Secure Streamlit App

This repository contains a minimal secure Streamlit web app with:

- User registration and login (passwords hashed with Argon2)
- Session handling using `st.session_state`
- Data submission (validated)

# Secure Streamlit App

Repositori ini berisi aplikasi web Streamlit minimal yang dirancang dengan aspek keamanan sebagai fokus utama. Fitur utamanya:

- Registrasi dan login pengguna (password di-hash menggunakan Argon2)
- Session handling menggunakan `st.session_state`
- Pengiriman data dari pengguna (divalidasi)
- Upload file dan sanitasi (images, PDF, ZIP)
- Download file dengan kontrol akses per pengguna

Persiapan

1. Buat virtual environment Python (disarankan):

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. (Opsional) set `APP_SECRET` di environment untuk produksi.

3. Jalankan aplikasi:

```bash
streamlit run app.py
```

Catatan Keamanan

- Password di-hash menggunakan `argon2-cffi`.
- File disimpan di bawah `data/uploads/{username}` dan hanya ditampilkan/diunduh oleh pemiliknya.
- Gambar yang diunggah divalidasi memakai Pillow dan ditulis ulang untuk menghapus metadata yang sensitif.
- PDF divalidasi dengan mencoba dibaca menggunakan `PyPDF2`.
- ZIP diperiksa untuk path traversal dan diekstrak dengan aman.
- Tidak ada secret yang di-hardcode; aplikasi membaca `APP_SECRET` dari environment.
- Proteksi mirip CSRF diimplementasikan melalui token per-sesi dan validasi sesi untuk aksi yang mengubah state.

Keterbatasan

- Ini adalah demo minimal. Untuk produksi Anda sebaiknya:
  - Menjalankan aplikasi di belakang HTTPS (mis. reverse proxy seperti nginx atau caddy)
  - Menggunakan session store yang lebih aman (server-side) dan secure cookies
  - Memperluas pemeriksaan tipe/isi file dan melakukan MIME type sniffing
  - Menambahkan rate limiting, logging, dan monitoring

Catatan setup macOS (masalah build yang sering muncul)

- Jika `pip install -r requirements.txt` gagal saat membangun wheel (error menyebut `pyarrow` atau `cmake`), biasanya penyebabnya:
  - Sistem belum memiliki build tools (`cmake`, Xcode command-line tools).
  - Anda memakai versi Python yang sangat baru (mis. Python 3.14) sehingga beberapa binary wheel belum tersedia.

- Solusi yang direkomendasikan:
  - Pasang Apple command-line tools dan Homebrew, lalu `cmake`:

```bash
xcode-select --install
# Jika belum punya Homebrew, ikuti instruksi di https://brew.sh
brew install cmake
```

  - Atau gunakan Python 3.11 yang lebih kompatibel dengan banyak binary wheels. Contoh memakai `pyenv`:

```bash
# install pyenv mengikuti petunjuk di https://github.com/pyenv/pyenv
pyenv install 3.11.10
pyenv local 3.11.10
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Jika Anda tidak ingin mengubah paket sistem, jalankan `setup.sh` di repo ini — skrip akan membuat venv dan mencoba memasang dependensi (tidak memasang paket sistem):

```bash
./setup.sh
```

Docker (alternatif yang disarankan)

Jika Anda ingin lingkungan terisolasi yang menghindari masalah build lokal, gunakan Docker. Repo ini menyediakan `Dockerfile` berbasis `python:3.11` sehingga banyak binary wheel tersedia.

Build dan jalankan:

```bash
docker build -t secure-streamlit-app .
docker run --rm -p 8501:8501 -v "$PWD/data":/app/data secure-streamlit-app
```

Buka aplikasi di `http://localhost:8501`.

Deploy ke VPS

- Di VPS (mis. Ubuntu), pasang Docker, lalu tarik dan jalankan image:

```bash
docker pull youruser/secure-streamlit-app:latest
docker run -d --name secure-streamlit-app -p 8501:8501 -v /opt/secure-streamlit/data:/app/data youruser/secure-streamlit-app:latest
```

- Atau gunakan skrip `deploy/deploy_vps.sh` yang disertakan: salin ke server dan jalankan dengan nama image:

```bash
./deploy/deploy_vps.sh youruser/secure-streamlit-app:latest
```

Template systemd

Terdapat template systemd di `deploy/secure-streamlit.service` yang dapat Anda sesuaikan. Ganti `${DOCKER_IMAGE}` dengan nama image Anda, salin ke `/etc/systemd/system/secure-streamlit.service`, lalu jalankan:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now secure-streamlit.service
sudo journalctl -u secure-streamlit -f
```

Pengingat keamanan untuk produksi

- Selalu jalankan di belakang TLS (nginx/caddy) dan aktifkan firewall. Jangan ekspos port Streamlit langsung ke internet publik.
- Simpan secret di secret store yang aman (atau environment/secret manager) dan jangan taruh credentials di repo.
- Jalankan container dengan user non-root bila memungkinkan dan mount hanya direktori yang dibutuhkan.


