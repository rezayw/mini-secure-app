# Mini Secure Web Application

Aplikasi web sederhana yang dikembangkan dengan Streamlit dan dilengkapi dengan berbagai fitur keamanan untuk melindungi dari serangan umum.

## 📋 Daftar Isi

- [Fitur Aplikasi](#fitur-aplikasi)
- [Fitur Keamanan](#fitur-keamanan)
- [Persyaratan Sistem](#persyaratan-sistem)
- [Instalasi](#instalasi)
- [Konfigurasi](#konfigurasi)
- [Menjalankan Aplikasi](#menjalankan-aplikasi)
- [Penggunaan](#penggunaan)
- [Struktur Project](#struktur-project)
- [Teknologi yang Digunakan](#teknologi-yang-digunakan)
- [Troubleshooting](#troubleshooting)

## 🚀 Fitur Aplikasi

### 1. **Manajemen Pengguna**
- Registrasi pengguna dengan validasi input yang ketat
- Login dan logout dengan session management
- Password strength indicator real-time saat registrasi
- Profile pengguna dengan nama lengkap

### 2. **Upload File**
- Mendukung berbagai format file: PDF, PNG, JPG, JPEG, WEBP, ZIP
- Batas ukuran file maksimal 10MB
- Preview otomatis untuk gambar
- Validasi dan sanitasi file sebelum disimpan
- Penyimpanan file terpisah per pengguna

### 3. **Submit Data**
- Form untuk mengirim komentar atau teks
- Batas karakter maksimal 500 karakter
- Sanitasi HTML otomatis untuk mencegah XSS

### 4. **Manajemen File**
- Daftar file yang telah diupload
- Download file dengan access control
- Informasi upload timestamp

## 🔒 Fitur Keamanan

Aplikasi ini mengimplementasikan berbagai best practice keamanan untuk melindungi dari serangan umum:

### 1. **Password Hashing dengan Argon2**
- Menggunakan algoritma Argon2id untuk hashing password
- Argon2 adalah pemenang Password Hashing Competition (2015)
- Resisten terhadap GPU cracking attacks dan side-channel attacks
- Tidak ada password disimpan dalam bentuk plaintext

**Implementasi:**
```python
# auth.py
from argon2 import PasswordHasher
ph = PasswordHasher()
password_hash = ph.hash(password)  # Saat registrasi
verified = ph.verify(hash, password)  # Saat login
```

### 2. **CSRF (Cross-Site Request Forgery) Protection**
- Token CSRF unik dibuat untuk setiap session
- Validasi token pada semua form submission (login, register, upload, submit data)
- Menggunakan constant-time comparison untuk mencegah timing attacks

**Implementasi:**
```python
# auth.py
import secrets
def validate_csrf_token(submitted_token, session_token):
    return secrets.compare_digest(submitted_token or '', session_token or '')
```

**Form dengan CSRF Protection:**
- Login form ✅
- Register form ✅
- Data submission form ✅
- File upload form ✅

### 3. **Rate Limiting untuk Login**
- Maksimal 5 percobaan login gagal
- Akun terkunci selama 15 menit setelah 5 kegagalan
- Tracking login attempts di database dengan timestamp
- Feedback waktu tersisa lockout kepada pengguna
- Reset counter otomatis setelah login berhasil

**Implementasi:**
```python
# auth.py
MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_DURATION_MINUTES = 15

def is_account_locked(username):
    # Check failed attempts in last 15 minutes
    threshold = datetime.now() - timedelta(minutes=LOCKOUT_DURATION_MINUTES)
    result = execute(
        "SELECT COUNT(*) as cnt FROM login_attempts WHERE username = ? 
         AND success = 0 AND attempted_at >= ?",
        (username, threshold)
    )
    return result['cnt'] >= MAX_LOGIN_ATTEMPTS
```

### 4. **Input Validation**
- **Username:** 3-30 karakter, hanya alfanumerik, dash, underscore
- **Full Name:** 3-100 karakter, huruf, spasi, titik, dash
- **Password Requirements:**
  - Minimal 8 karakter
  - Minimal 1 huruf besar (A-Z)
  - Minimal 1 huruf kecil (a-z)
  - Minimal 1 angka (0-9)
  - Minimal 1 karakter spesial (@#$%^&*!-)
- **Data Submission:** Minimal 3 karakter, maksimal 500 karakter

### 5. **XSS (Cross-Site Scripting) Prevention**
- Sanitasi HTML menggunakan library `bleach`
- Whitelist tag HTML yang aman: `<b>`, `<i>`, `<u>`, `<em>`, `<strong>`, `<p>`, `<br>`
- Semua tag dan atribut berbahaya dihapus otomatis
- Diterapkan pada:
  - Username display
  - Filename display
  - User-submitted content

**Implementasi:**
```python
# auth.py
import bleach
def sanitize_html(text):
    if not text:
        return ''
    allowed_tags = ['b', 'i', 'u', 'em', 'strong', 'p', 'br']
    return bleach.clean(text, tags=allowed_tags, strip=True)
```

### 6. **File Upload Sanitization**
- **Extension Whitelist:** Hanya PDF, PNG, JPG, JPEG, WEBP, ZIP
- **File Size Limit:** Maksimal 10MB untuk mencegah DoS
- **Content Validation:**
  - **Images:** Validasi dengan PIL (Pillow), metadata EXIF dihapus
  - **PDF:** Validasi dengan PyPDF2
  - **ZIP:** Cek path traversal (../ dan absolute paths)
- **Empty File Detection:** Reject file kosong
- **Secure Filename:** Sanitasi filename untuk mencegah directory traversal

**Implementasi:**
```python
# file_utils.py
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

def sanitize_and_save(file_bytes, orig_name, dest_dir):
    # 1. Check file size
    if len(file_bytes) > MAX_FILE_SIZE:
        raise FileSanitizationError('File terlalu besar. Maksimal 10MB')
    
    # 2. Check empty file
    if len(file_bytes) == 0:
        raise FileSanitizationError('File kosong tidak diperbolehkan')
    
    # 3. Validate extension
    # 4. Validate content based on type
    # 5. Remove metadata (for images)
    # 6. Save with secure random filename
```

### 7. **Access Control**
- Setiap user hanya bisa mengakses file miliknya sendiri
- Direktori upload terpisah per username
- Validasi user_id sebelum akses file
- Session timeout otomatis untuk keamanan

### 8. **Secure Session Management**
- Session token random menggunakan `secrets.token_hex()`
- CSRF token baru di-generate setiap session
- Session expiry setelah 30 menit inaktivitas
- Auto-logout pada session expiry

### 9. **Secure Database Practices**
- Parameterized queries untuk mencegah SQL Injection
- Password hash tidak pernah direturn dalam query result
- Foreign key constraints untuk integritas data
- Index pada kolom yang sering diquery (login_attempts)

### 10. **Logging dan Monitoring**
- Logging semua aktivitas penting:
  - Login attempts (sukses dan gagal)
  - Registrasi user baru
  - File upload
  - Data submission
  - Security violations (CSRF, validation errors)
- Log level: INFO untuk aktivitas normal, WARNING untuk suspicious activity, ERROR untuk failures

### 11. **Environment Variables**
- Secret keys disimpan di `.env` file (tidak di-commit ke Git)
- Tidak ada hardcoded credentials dalam source code
- Menggunakan `python-dotenv` untuk load environment variables

### 12. **Error Handling yang Aman**
- Error messages tidak mengekspos informasi sensitif sistem
- Generic error messages untuk user
- Detail error hanya di log (tidak ditampilkan ke user)
- Custom exception classes untuk handling yang lebih baik

## 📦 Persyaratan Sistem

- **Python:** 3.8 atau lebih tinggi (direkomendasikan Python 3.12)
- **OS:** Windows, Linux, atau macOS
- **Browser:** Chrome, Firefox, Edge, Safari (versi terbaru)
- **Disk Space:** Minimal 100MB untuk aplikasi dan dependencies

## 🛠 Instalasi

### 1. Clone Repository

```bash
git clone https://github.com/username/mini-secure-app.git
cd mini-secure-app
```

### 2. Buat Virtual Environment (Opsional tapi Direkomendasikan)

**Windows:**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Linux/macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

Dependencies yang akan diinstall:
- `streamlit>=1.22.0` - Web framework
- `argon2-cffi>=21.3.0` - Password hashing
- `Pillow>=10.0.0` - Image validation
- `PyPDF2>=3.0.0` - PDF validation
- `python-dotenv>=1.0.0` - Environment variables
- `bleach>=6.0.0` - HTML sanitization

## ⚙ Konfigurasi

### 1. Buat File Environment Variables

Copy file `.env.example` ke `.env`:

```bash
cp .env.example .env
```

### 2. Edit File `.env`

Buka `.env` dan ubah nilai-nilai berikut:

```env
# Application Secret (untuk session management dan CSRF tokens)
APP_SECRET=your_random_secret_key_here_change_this_to_random_string

# Streamlit Secret (optional, untuk additional security)
STREAMLIT_SECRET=your_streamlit_secret_here_change_this_too
```

**Cara generate random secret:**

**Windows PowerShell:**
```powershell
-join ((65..90) + (97..122) + (48..57) | Get-Random -Count 32 | ForEach-Object {[char]$_})
```

**Linux/macOS:**
```bash
openssl rand -hex 32
```

**Python:**
```python
python -c "import secrets; print(secrets.token_hex(32))"
```

## ▶ Menjalankan Aplikasi

### Development Mode

```bash
streamlit run app.py
```

Aplikasi akan berjalan di: **http://localhost:8501**

### Production Mode (dengan custom port)

```bash
streamlit run app.py --server.port 8080 --server.address 0.0.0.0
```

### Options Tambahan

```bash
# Disable auto-reload
streamlit run app.py --server.runOnSave false

# Custom theme
streamlit run app.py --theme.base light
```

## 📖 Penggunaan

### 1. Registrasi Pengguna Baru

1. Buka aplikasi di browser
2. Klik **"Register"** di sidebar
3. Isi form:
   - **Nama Lengkap**: Nama asli Anda (3-100 karakter)
   - **Username**: Username unik (3-30 karakter alfanumerik)
   - **Password**: Password yang kuat (min 8 karakter, kombinasi huruf besar/kecil/angka/simbol)
   - **Konfirmasi Password**: Ulangi password yang sama
4. Perhatikan **Password Strength Indicator** untuk memastikan password cukup kuat
5. Klik **"Register"**
6. Jika berhasil, Anda akan diarahkan ke halaman login

### 2. Login

1. Klik **"Login"** di sidebar
2. Masukkan username dan password
3. Klik **"Login"**
4. Jika berhasil, Anda akan masuk ke dashboard

**Note:** Setelah 5 kali percobaan login gagal, akun akan terkunci selama 15 menit.

### 3. Upload File

1. Setelah login, klik **"Upload"** di sidebar
2. Klik area upload atau drag & drop file
3. File yang didukung: PDF, PNG, JPG, JPEG, WEBP, ZIP (max 10MB)
4. Untuk gambar, preview akan ditampilkan otomatis
5. File akan tersimpan di akun Anda

### 4. Submit Data/Komentar

1. Klik **"Submit Data"** di sidebar
2. Ketik komentar Anda (3-500 karakter)
3. Klik **"Kirim"**
4. Data akan disimpan dengan HTML sanitization otomatis

### 5. Lihat File Saya

1. Klik **"My Files"** di sidebar
2. Daftar semua file yang pernah Anda upload akan ditampilkan
3. Klik tombol **"Download"** untuk download file

### 6. Logout

1. Klik **"Logout"** di sidebar
2. Session akan dihapus dan Anda akan kembali ke halaman home

## 📁 Struktur Project

```
mini-secure-app/
├── app.py                  # Main application file
├── auth.py                 # Authentication & security utilities
├── db.py                   # Database initialization & queries
├── file_utils.py           # File upload sanitization
├── requirements.txt        # Python dependencies
├── .env.example           # Environment variables template
├── .env                   # Environment variables (gitignored)
├── .gitignore            # Git ignore rules
├── README.md             # This file
├── ANALYSIS.md           # Security analysis document
├── uploads/              # User uploaded files (gitignored)
│   └── username/         # Per-user directories
└── app_database.db       # SQLite database (gitignored)
```

### Database Schema

```sql
-- Users table
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    full_name TEXT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Files table
CREATE TABLE files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    orig_name TEXT NOT NULL,
    stored_name TEXT NOT NULL,
    mime TEXT,
    size INTEGER,
    uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- Submissions table
CREATE TABLE submissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    content TEXT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- Login attempts table (for rate limiting)
CREATE TABLE login_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL,
    success INTEGER NOT NULL DEFAULT 0,
    attempted_at DATETIME NOT NULL,
    ip_address TEXT
);

CREATE INDEX idx_login_attempts_username ON login_attempts(username, attempted_at);
```

## 🧰 Teknologi yang Digunakan

| Teknologi | Versi | Fungsi |
|-----------|-------|--------|
| Python | 3.12+ | Programming language |
| Streamlit | 1.22.0+ | Web framework |
| SQLite | 3.x | Database |
| Argon2 | 21.3.0+ | Password hashing |
| Pillow | 10.0.0+ | Image processing & validation |
| PyPDF2 | 3.0.0+ | PDF validation |
| Bleach | 6.0.0+ | HTML sanitization |
| python-dotenv | 1.0.0+ | Environment variables |

## 🧪 Testing

### Manual Testing Checklist

**Security Features:**
- [ ] CSRF Protection: Coba submit form dengan token yang salah
- [ ] Rate Limiting: Coba login gagal 5x, akun harus terkunci 15 menit
- [ ] File Size Limit: Coba upload file > 10MB, harus ditolak
- [ ] XSS Prevention: Coba submit `<script>alert('XSS')</script>`, harus di-sanitize
- [ ] File Validation: Coba upload file dengan extension berbahaya (.exe), harus ditolak
- [ ] SQL Injection: Coba input `' OR '1'='1` di username, harus aman
- [ ] Access Control: Coba akses file user lain, harus ditolak

**Functional Features:**
- [ ] Registrasi dengan password kuat dan lemah
- [ ] Login dengan credentials benar dan salah
- [ ] Upload berbagai jenis file (PDF, image, ZIP)
- [ ] Submit data dengan berbagai panjang teks
- [ ] Download file yang telah diupload
- [ ] Logout dan cek session terhapus

## 🐛 Troubleshooting

### Error: "Module not found"
```bash
# Pastikan virtual environment aktif dan install ulang dependencies
pip install -r requirements.txt
```

### Error: "Database is locked"
```bash
# Tutup semua koneksi database dan restart aplikasi
# Atau hapus app_database.db dan restart (data akan hilang)
```

### Error: "CSRF token validation failed"
```bash
# Refresh halaman di browser untuk generate token baru
# Clear browser cache jika masih error
```

### Upload file gagal
```bash
# Cek ukuran file (max 10MB)
# Cek extension file (hanya PDF, PNG, JPG, JPEG, WEBP, ZIP)
# Cek permissions direktori uploads/
```

## 📝 Changelog

### Version 1.0.0 (2024-12-07)
- ✅ Initial release
- ✅ Argon2 password hashing
- ✅ CSRF protection on all forms
- ✅ Login rate limiting (5 attempts, 15min lockout)
- ✅ XSS prevention with HTML sanitization
- ✅ File upload validation & sanitization
- ✅ 10MB file size limit
- ✅ Access control for file downloads
- ✅ Secure session management
- ✅ Comprehensive logging
- ✅ Environment variables for secrets

## 👥 Kelompok / Tim

**Mata Kuliah:** Keamanan Informasi / Cybersecurity  
**Institusi:** Institut Teknologi Bandung (ITB)  
**Deadline:** 9 Januari 2026

**Anggota Tim:**
- [Nama Anggota 1] - [NIM]
- [Nama Anggota 2] - [NIM]
- [Nama Anggota 3] - [NIM]
- [Nama Anggota 4] - [NIM]

## 📄 Lisensi

Project ini dibuat untuk keperluan tugas kuliah.

---

**Built with ❤️ for ITB Cybersecurity Course**


