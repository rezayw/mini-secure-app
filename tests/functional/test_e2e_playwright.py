from playwright.sync_api import sync_playwright
import tempfile
import base64
import time
import os


def make_png(path):
    # 1x1 transparent PNG
    data = base64.b64decode(
        'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR4nGNgYAAAAAMAASsJTYQAAAAASUVORK5CYII='
    )
    with open(path, 'wb') as f:
        f.write(data)


def test_register_login_upload():
    url = os.environ.get('BASE_URL', 'http://localhost:8501')
    username = f'e2e_user_{int(time.time())}'
    # Use a password that satisfies the app's strength rules
    password = 'Secure123!'

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url)

        # Click Register in the sidebar radio group
        page.locator('div[role="radiogroup"] label', has_text='Register').click()
        # Fill register form (Nama Lengkap, Username, Password, Konfirmasi Password)
        page.locator('input[aria-label="Nama Lengkap"]').fill('E2E Test User')
        page.locator('input[aria-label="Username"]').fill(username)
        page.locator('input[aria-label="Password"]').fill(password)
        page.locator('input[aria-label="Konfirmasi Password"]').fill(password)
        # Click the form submit button (role=button)
        page.get_by_role('button', name='Register').click()

        # Wait for success message
        page.wait_for_selector('text=Registrasi berhasil', timeout=5000)

        # Now login (click sidebar radio entry)
        page.locator('div[role="radiogroup"] label', has_text='Login').click()
        page.locator('input[aria-label="Username"]').fill(username)
        page.locator('input[aria-label="Password"]').fill(password)
        page.get_by_role('button', name='Login').click()

        # Wait for sidebar logged in message (allow extra time for rerun)
        page.wait_for_timeout(2000)
        # First wait for the "Logged in as" label, then for the username
        # Use the hidden test marker we add in the sidebar: data-testid="logged-username"
        page.wait_for_selector('[data-testid="logged-username"]', timeout=10000)
        page.wait_for_selector(f'text={username}', timeout=10000)

        # Go to Upload File
        page.get_by_text('Upload File').click()

        # Create temporary PNG to upload
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
            make_png(tmp.name)
            tmp_path = tmp.name

        # Set file input
        page.set_input_files('input[type="file"]', tmp_path)

        # Wait for success message
        page.wait_for_selector('text=File berhasil diunggah', timeout=8000)

        browser.close()
