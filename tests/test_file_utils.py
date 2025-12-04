import file_utils

def test_secure_filename():
    s = file_utils.secure_filename('my file@name!.pdf')
    assert ' ' not in s
    assert s != ''

def test_allowed_extension():
    assert file_utils.allowed_extension('doc.pdf')
    assert file_utils.allowed_extension('image.JPG')
    assert not file_utils.allowed_extension('malicious.exe')
