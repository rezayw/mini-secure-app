import os
import streamlit as st
from datetime import datetime, timedelta
from db import init_db, execute
import auth
import file_utils
import logging
import re

# Small UI polish: simple CSS for cards and spacing
GLOBAL_CSS = """
<style>
/* ITB-inspired palette: deep-blue primary + gold accent */
:root{--itb-blue:#0b2f6f;--itb-gold:#ffd100;--muted:#6b7280}
.card{background:linear-gradient(180deg,#ffffff,#f5f8ff);padding:18px;border-radius:10px;box-shadow:0 6px 18px rgba(11,47,111,0.08);border:1px solid rgba(11,47,111,0.04)}
.hero{padding:20px;border-radius:12px;background:linear-gradient(90deg,rgba(11,47,111,0.06),#ffffff);border-left:6px solid var(--itb-blue)}
.brand-header{display:flex;align-items:center;gap:12px}
.brand-circle{width:40px;height:40px;border-radius:50%;background:var(--itb-blue);display:inline-block;box-shadow:0 4px 12px rgba(11,47,111,0.12);}
.brand-title{font-weight:700;color:var(--itb-blue);font-size:18px}
.small-muted{color:var(--muted);font-size:13px}
.strength-bar{height:10px;border-radius:6px;overflow:hidden;background:#e6e6e6}
.strength-fill{height:100%;background:linear-gradient(90deg,var(--itb-gold),var(--itb-blue));width:0%}
.itb-accent{color:var(--itb-blue);font-weight:600}
.itb-cta{background:var(--itb-blue);color:#fff;padding:8px 12px;border-radius:8px;text-decoration:none}
</style>
"""
BASE_DIR = os.path.dirname(__file__)
UPLOAD_ROOT = os.path.join(BASE_DIR, 'data', 'uploads')

init_db()

# Logging setup - production-ready
logger = logging.getLogger("secure_streamlit")
if not logger.handlers:
    h = logging.StreamHandler()
    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    h.setFormatter(formatter)
    logger.addHandler(h)
    logger.setLevel(logging.INFO)

# Define acceptable exceptions for logging
class AppException(Exception):
    """Base exception for application errors"""
    pass

class ValidationException(AppException):
    """Raised when user input validation fails"""
    pass

class DatabaseException(AppException):
    """Raised when database operations fail"""
    pass

class AuthenticationException(AppException):
    """Raised when authentication fails"""
    pass

def get_env_secret():
    secret = os.environ.get('APP_SECRET')
    if not secret:
        secret = os.environ.get('STREAMLIT_SECRET')
    return secret

def ensure_session():
    # Use top-level session_state keys (avoid nested dict which may not persist)
    if 'session_token' not in st.session_state:
        st.session_state['csrf_token'] = auth.generate_csrf_token()
        st.session_state['session_token'] = None
        st.session_state['session_expires'] = None
        st.session_state['username'] = None
        st.session_state['user_id'] = None

def login_user(user_row):
    """Log in a user by setting session state."""
    try:
        token = auth.generate_session_token()
        st.session_state['session_token'] = token
        st.session_state['username'] = user_row['username']
        st.session_state['user_id'] = user_row['id']
        st.session_state['session_expires'] = (datetime.utcnow() + timedelta(minutes=auth.SESSION_TIMEOUT_MINUTES)).isoformat()
        logger.info('Session created for user: %s', user_row['username'])
    except Exception as e:
        logger.error('Failed to create session for user %s: %s', user_row.get('username', 'unknown'), str(e))
        raise AppException('Failed to create session')

def logout_user():
    """Log out current user and reset session."""
    try:
        username = st.session_state.get('username', 'unknown')
        for k in ('session_token', 'username', 'user_id', 'session_expires'):
            if k in st.session_state:
                del st.session_state[k]
        st.session_state['csrf_token'] = auth.generate_csrf_token()
        logger.info('User logged out: %s', username)
    except Exception as e:
        logger.error('Error during logout: %s', str(e))
        raise AppException('Failed to logout')

def is_logged_in():
    """Check if user session is valid and not expired."""
    try:
        token = st.session_state.get('session_token')
        if not token:
            return False
        expires = st.session_state.get('session_expires')
        if expires:
            try:
                if datetime.fromisoformat(expires) < datetime.utcnow():
                    logger.debug('Session expired for user: %s', st.session_state.get('username', 'unknown'))
                    return False
            except Exception as e:
                logger.warning('Error checking session expiry: %s', str(e))
                return False
        return True
    except Exception as e:
        logger.error('Error in is_logged_in: %s', str(e))
        return False

def require_login():
    if not is_logged_in():
        st.warning('Anda harus login untuk mengakses halaman ini.')
        st.stop()


def inject_global_css():
    try:
        st.markdown(GLOBAL_CSS, unsafe_allow_html=True)
    except Exception:
        # If markdown injection fails for any Streamlit environment, ignore
        pass

def register_flow():
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.header('Register')
    cols = st.columns([1,2,1])
    with cols[1]:
        with st.form('register_form'):
            fullname = st.text_input('Nama Lengkap', placeholder='Contoh: John Doe', key='register_fullname')
            username = st.text_input('Username', placeholder='3-30 alfanumerik, dash, underscore', key='register_username')
            password = st.text_input('Password', type='password', key='register_password')
            password_confirm = st.text_input('Konfirmasi Password', type='password', key='register_password_confirm')
            submit = st.form_submit_button('Register')
    st.markdown('</div>', unsafe_allow_html=True)
    
    if submit:
        try:
            # Validate fullname
            if not auth.valid_fullname(fullname):
                raise ValidationException('Nama lengkap harus 3-100 karakter (huruf, spasi, tanda hubung, titik saja)')
            
            # Validate username
            if not auth.valid_username(username):
                raise ValidationException('Username invalid: gunakan 3-30 karakter alfanumerik, dash atau underscore')
            
            # Validate password match
            if password != password_confirm:
                raise ValidationException('Password dan konfirmasi password tidak cocok')
            
            # Validate password strength
            if not auth.valid_password(password):
                strength = auth.check_password_strength(password)
                error_msg = 'Password tidak memenuhi kriteria keamanan:\n'
                for msg in strength['messages']:
                    error_msg += f"  • {msg}\n"
                raise ValidationException(error_msg)
            
            # Create user
            ok = auth.create_user(username, password, fullname)
            if not ok:
                raise DatabaseException('Username mungkin sudah terpakai atau terjadi error database')
            
            st.success('Registrasi berhasil. Silakan login.')
            st.session_state['login_username'] = username
            st.session_state['nav_to_login'] = True
            logger.info('New user registered: %s (full_name: %s)', username, fullname)
            st.rerun()
            
        except ValidationException as e:
            st.error(str(e))
            logger.warning('Validation error during registration: %s', str(e))
        except DatabaseException as e:
            st.error(f'Error database: {str(e)}')
            logger.error('Database error during user creation for %s: %s', username, str(e))
        except Exception as e:
            st.error('Terjadi kesalahan sistem. Silakan coba lagi.')
            logger.exception('Unexpected error creating user %s: %s', username, str(e))
    
    # Show password strength indicator
    st.subheader('Kriteria Password Aman')
    if st.session_state.get('register_password'):
        password = st.session_state.get('register_password')
        strength = auth.check_password_strength(password)
        cols = st.columns(5)
        criteria = [
            ('8+ Karakter', len(password) >= 8),
            ('Huruf Besar', bool(re.search(r'[A-Z]', password))),
            ('Huruf Kecil', bool(re.search(r'[a-z]', password))),
            ('Angka', bool(re.search(r'\d', password))),
            ('Spesial', bool(re.search(r'[@#$%^&*!\-]', password)))
        ]
        for i, (label, met) in enumerate(criteria):
            with cols[i]:
                icon = '✅' if met else '❌'
                st.write(f"{icon} {label}")

        # Visual strength bar
        pct = int((strength['score'] / 5.0) * 100)
        st.markdown(f'<div class="small-muted">Kekuatan password: {pct}%</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="strength-bar" aria-hidden="true"><div class="strength-fill" style="width:{pct}%"></div></div>', unsafe_allow_html=True)
        # Color-coded strength message
        if strength['score'] == 5:
            st.success('Password sangat kuat! ✨')
        elif strength['score'] >= 4:
            st.info('Password kuat')
        elif strength['score'] >= 3:
            st.warning('Password sedang, bisa ditingkatkan')
        else:
            st.error('Password lemah, tambahkan lebih banyak variasi')

def login_flow():
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.header('Login')
    cols = st.columns([1,2,1])
    with cols[1]:
        with st.form('login_form'):
            username = st.text_input('Username', key='login_username')
            password = st.text_input('Password', type='password', key='login_password')
            submit = st.form_submit_button('Login')
    st.markdown('</div>', unsafe_allow_html=True)
    if submit:
        try:
            # If the form submitted an empty username, fall back to any prefilling
            if not username and st.session_state.get('login_username'):
                username = st.session_state.get('login_username')
            
            if not username or not password:
                raise ValidationException('Username dan password harus diisi')
            
            user = auth.get_user_by_username(username)
            if not user:
                logger.warning('Login attempt with non-existent username: %s', username)
                raise AuthenticationException('Username atau password salah')
            
            verified = auth.verify_password(user['password_hash'], password)
            if not verified:
                logger.warning('Failed login attempt for user: %s (incorrect password)', username)
                raise AuthenticationException('Username atau password salah')
            
            login_user(user)
            st.success('Login berhasil!')
            st.rerun()
            
        except ValidationException as e:
            st.error(str(e))
            logger.warning('Validation error during login: %s', str(e))
        except AuthenticationException as e:
            st.error(str(e))
        except AppException as e:
            st.error(f'Error: {str(e)}')
            logger.error('Application error during login: %s', str(e))
        except Exception as e:
            st.error('Terjadi kesalahan saat login. Silakan coba lagi.')
            logger.exception('Unexpected error during login for %s: %s', username, str(e))

def submit_data_flow():
    require_login()
    st.header('Submit Data')
    with st.form('data_form'):
        content = st.text_area('Tulis komentar (max 500 karakter)', max_chars=500)
        submit = st.form_submit_button('Kirim')
    if submit:
        try:
            # simple validation
            if not content or len(content.strip()) < 3:
                raise ValidationException('Konten terlalu pendek (min 3 karakter)')
            
            user_id = st.session_state.get('user_id')
            if not user_id:
                raise AppException('User ID tidak ditemukan')
            
            execute('INSERT INTO submissions (user_id, content) VALUES (?, ?)', 
                    (user_id, content.strip()), commit=True)
            st.success('Data berhasil disubmit')
            logger.info('Submission stored for user %s', st.session_state.get('username'))
        except ValidationException as e:
            st.error(str(e))
            logger.warning('Validation error submitting data: %s', str(e))
        except DatabaseException as e:
            st.error('Gagal menyimpan data ke database')
            logger.error('Database error storing submission for %s: %s', st.session_state.get('username'), str(e))
        except Exception as e:
            st.error('Gagal menyimpan data. Silakan coba lagi.')
            logger.exception('Error storing submission for %s: %s', st.session_state.get('username'), str(e))

def upload_flow():
    require_login()
    st.header('Upload File')
    st.write('Ekstensi yang diizinkan: PDF, JPEG, PNG, WEBP, ZIP')
    st.info('Tarik dan lepas file di area ini atau klik tombol untuk memilih file.')
    uploaded = st.file_uploader('Pilih file', type=list(file_utils.ALLOWED_EXT), accept_multiple_files=False)
    if uploaded is not None:
        try:
            # Show quick preview for images
            try:
                if (uploaded.type or '').startswith('image'):
                    st.image(uploaded, caption='Preview', use_column_width=True)
            except Exception:
                # preview is best-effort and should not block upload
                pass
            orig_name = uploaded.name
            if not file_utils.allowed_extension(orig_name):
                raise ValidationException('Tipe file tidak diizinkan')
            
            data = uploaded.getvalue()
            user_id = st.session_state.get('user_id')
            username = st.session_state.get('username')
            
            if not user_id or not username:
                raise AppException('User ID atau username tidak ditemukan')
            
            user_dir = os.path.join(UPLOAD_ROOT, str(username))
            stored_name = file_utils.sanitize_and_save(data, orig_name, user_dir)
            mime = uploaded.type or 'application/octet-stream'
            size = len(data)
            
            execute('INSERT INTO files (user_id, orig_name, stored_name, mime, size) VALUES (?, ?, ?, ?, ?)', 
                    (user_id, orig_name, stored_name, mime, size), commit=True)
            
            st.success('File berhasil diunggah')
            logger.info('File uploaded: %s (size: %d bytes) by user %s', orig_name, size, username)
            
        except ValidationException as e:
            st.error(str(e))
            logger.warning('Validation error during file upload: %s', str(e))
        except file_utils.FileSanitizationError as e:
            st.error(f'File tidak valid: {str(e)}')
            logger.warning('File sanitization failed for %s: %s', orig_name if 'orig_name' in locals() else 'unknown', str(e))
        except DatabaseException as e:
            st.error('Gagal menyimpan file ke database')
            logger.error('Database error saving file %s for user %s: %s', 
                        orig_name if 'orig_name' in locals() else 'unknown', 
                        st.session_state.get('username'), str(e))
        except Exception as e:
            st.error('Terjadi kesalahan saat upload. Silakan coba lagi.')
            logger.exception('Unexpected error uploading file %s for user %s: %s', 
                            orig_name if 'orig_name' in locals() else 'unknown',
                            st.session_state.get('username'), str(e))

def my_files_flow():
    require_login()
    st.header('My Files')
    try:
        user_id = st.session_state.get('user_id')
        if not user_id:
            raise AppException('User ID tidak ditemukan')
        
        rows = execute('SELECT * FROM files WHERE user_id = ? ORDER BY uploaded_at DESC', 
                      (user_id,), fetchall=True)
        
        if not rows:
            st.info('Belum ada file.')
            logger.debug('No files found for user %s', st.session_state.get('username'))
            return
        
        for r in rows:
            cols = st.columns([3,1,1])
            cols[0].write(f"**{r['orig_name']}**\nUploaded: {r['uploaded_at']}")
            file_path = os.path.join(UPLOAD_ROOT, str(st.session_state.get('username')), r['stored_name'])
            
            if os.path.exists(file_path):
                try:
                    with open(file_path, 'rb') as f:
                        data = f.read()
                    cols[2].download_button('Download', data, file_name=r['orig_name'])
                except Exception as e:
                    cols[2].write('Error')
                    logger.error('Error reading file %s for download: %s', r['stored_name'], str(e))
            else:
                cols[2].write('Missing')
                logger.warning('Missing file: %s for user %s', r['stored_name'], st.session_state.get('username'))
    except AppException as e:
        st.error(str(e))
        logger.error('Application error in my_files_flow: %s', str(e))
    except Exception as e:
        st.error('Terjadi kesalahan saat memuat files')
        logger.exception('Error loading files for user %s: %s', st.session_state.get('username'), str(e))

def main():
    st.set_page_config(page_title='Secure Streamlit App', page_icon='🔒', layout='wide', initial_sidebar_state='expanded')
    ensure_session()
    # Inject global CSS for small UI polish
    inject_global_css()

    st.sidebar.title('Navigation')
    # Sidebar brand block
    try:
        st.sidebar.markdown('<div style="display:flex;align-items:center;gap:10px;margin-bottom:8px"><div style="width:36px;height:36px;border-radius:50%;background:var(--itb-blue)"></div><div style="font-weight:700;color:var(--itb-blue)">ITB SecureApp</div></div>', unsafe_allow_html=True)
    except Exception:
        pass
    menu = ['Home', 'Register', 'Login']
    if is_logged_in():
        menu += ['Submit Data', 'Upload File', 'My Files', 'Logout']
    # Decide initial index for the radio. If register requested navigation, use that.
    default_index = 0
    if st.session_state.get('nav_to_login'):
        try:
            default_index = menu.index('Login')
        except Exception:
            default_index = 0
        # consume the flag so it doesn't persist
        del st.session_state['nav_to_login']
    # Give the radio a stable key so it preserves selection across reruns
    choice = st.sidebar.radio('Go to', menu, index=default_index, key='main_menu')

    st.sidebar.write('')
    if is_logged_in():
        user = st.session_state.get('username')
        st.sidebar.write(f"Logged in as: **{user}**")
        # Add a small test-friendly marker so E2E tests can reliably detect login state.
        # It's safe because it only exposes the username in the sidebar UI for authenticated users.
        st.sidebar.markdown(f'<div data-testid="logged-username">{user}</div>', unsafe_allow_html=True)

    if choice == 'Home':
        # Branded hero section following ITB color palette
        st.markdown('<div class="hero card">', unsafe_allow_html=True)
        cols = st.columns([1,3])
        with cols[0]:
            st.markdown('<div class="brand-circle" aria-hidden="true"></div>', unsafe_allow_html=True)
        with cols[1]:
            st.markdown('<div class="brand-header"><div class="brand-title">Institut Teknologi - SecureApp</div></div>', unsafe_allow_html=True)
            st.markdown('<p class="small-muted">Aplikasi contoh dengan autentikasi, pengunggahan file, dan sanitasi. Warna tema mengikuti palet ITB.</p>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
    elif choice == 'Register':
        register_flow()
    elif choice == 'Login':
        login_flow()
    elif choice == 'Submit Data':
        submit_data_flow()
    elif choice == 'Upload File':
        upload_flow()
    elif choice == 'My Files':
        my_files_flow()
    elif choice == 'Logout':
        logout_user()
        st.success('Logged out')

if __name__ == '__main__':
    main()
