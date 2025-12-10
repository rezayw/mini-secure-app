
import os
import io
import zipfile
import secrets

ALLOWED_EXT = {"pdf", "png", "jpg", "jpeg", "webp", "zip"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB limit

class FileSanitizationError(Exception):
    """Raised when file validation or sanitization fails"""
    pass

def secure_filename(filename: str) -> str:
    # Minimal secure filename implementation
    keep = []
    for ch in filename:
        if ch.isalnum() or ch in (" ", ".", "-", "_"):
            keep.append(ch)
    name = "".join(keep).strip().replace(" ", "_")
    if not name:
        name = secrets.token_hex(8)
    return name

def allowed_extension(filename: str) -> bool:
    ext = filename.rsplit('.', 1)[-1].lower()
    return ext in ALLOWED_EXT

def validate_image_bytes(data: bytes) -> str:
    try:
        from PIL import Image
        img = Image.open(io.BytesIO(data))
        img.verify()
        fmt = img.format.lower()
        if fmt == 'jpeg':
            fmt = 'jpg'
        return fmt
    except Exception:
        return ''

def validate_pdf_bytes(data: bytes) -> bool:
    try:
        from PyPDF2 import PdfReader
        PdfReader(io.BytesIO(data))
        return True
    except Exception:
        return False

def sanitize_and_save(file_bytes: bytes, orig_name: str, dest_dir: str) -> str:
    # Validate file size
    if len(file_bytes) > MAX_FILE_SIZE:
        raise FileSanitizationError(f'File terlalu besar. Maksimal {MAX_FILE_SIZE / (1024*1024):.0f}MB')
    
    if len(file_bytes) == 0:
        raise FileSanitizationError('File kosong tidak dapat diupload')
    
    # Lazy-import heavy libs inside functions to avoid forcing them for light tests
    os.makedirs(dest_dir, exist_ok=True)
    ext = orig_name.rsplit('.', 1)[-1].lower() if '.' in orig_name else ''
    
    if not ext or ext not in ALLOWED_EXT:
        raise FileSanitizationError(f'Ekstensi file tidak diizinkan. Hanya: {", ".join(ALLOWED_EXT)}')
    
    safe_name = secure_filename(orig_name)
    stored_name = f"{secrets.token_hex(8)}_{safe_name}"
    path = os.path.join(dest_dir, stored_name)

    if ext in ('jpg', 'jpeg', 'png', 'webp'):
        fmt = validate_image_bytes(file_bytes)
        if not fmt or fmt not in ('jpg', 'png', 'webp'):
            raise FileSanitizationError('File gambar tidak valid atau rusak')
        # rewrite image to strip metadata
        from PIL import Image
        img = Image.open(io.BytesIO(file_bytes)).convert('RGB')
        img.save(path)
    elif ext == 'pdf':
        if not validate_pdf_bytes(file_bytes):
            raise FileSanitizationError('File PDF tidak valid atau rusak')
        with open(path, 'wb') as f:
            f.write(file_bytes)
    elif ext == 'zip':
        # check zip for path traversal and safe extraction
        with zipfile.ZipFile(io.BytesIO(file_bytes)) as z:
            for zi in z.infolist():
                if zi.filename.startswith('..') or os.path.isabs(zi.filename):
                    raise FileSanitizationError('File ZIP mengandung path berbahaya')
            z.extractall(dest_dir)
        # also store original zip
        zip_path = path
        with open(zip_path, 'wb') as f:
            f.write(file_bytes)
        stored_name = os.path.basename(zip_path)
    else:
        raise FileSanitizationError(f'Ekstensi tidak diizinkan. Hanya: {", ".join(ALLOWED_EXT)}')

    return stored_name
