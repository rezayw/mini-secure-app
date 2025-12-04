import auth

def test_valid_username():
    assert auth.valid_username('user_123')
    assert not auth.valid_username('no spaces')
    assert not auth.valid_username('ab')  # too short

def test_valid_password():
    # Valid password: 8+ chars, uppercase, lowercase, digit, special char
    assert auth.valid_password('Secure123!')
    assert auth.valid_password('MyPass#456')
    # Invalid passwords
    assert not auth.valid_password('short')  # too short
    assert not auth.valid_password('NoDigit!')  # no digit
    assert not auth.valid_password('nouppercase1!')  # no uppercase
    assert not auth.valid_password('NOLOWERCASE1!')  # no lowercase
    assert not auth.valid_password('NoSpecialChar1')  # no special char
