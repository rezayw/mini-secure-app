Instructions

Buat sebuah aplikasi web dengan Framework pakai Streamlit

Fitur Minimal 

- User Management 
- Register 
- Login (password hashed!) 
- Session handling 
- Data Submission 
- Form untuk submit data (contoh: teks, komentar, dll.) 
- Upload file (pastikan ada sanitasi file) 
- File Download 
- File yang sudah diunggah harus dapat di-download oleh user ekstensi yang diperbolehkan hanya PDF, JPEG, PNG, WEBP
- Perhatikan authorization (jangan sampai file user A bisa diunduh user B) 


Aspek Security yang wajib diperhatikan 

- Password hashing pakai argon2
- CSRF protection 
- Input validation 
- File upload sanitization 
- Access control untuk download 
- Tidak boleh hardcoded secrets 
- Tidak boleh menyimpan password plaintext 
- Session harus secure 
