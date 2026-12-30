import base64
import getpass
import hashlib
import json
import os
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_INPUT = SCRIPT_DIR / 'bookmarks.html'
DEFAULT_OUTPUT = SCRIPT_DIR.parent / 'dist' / 'data.json'
ITERATIONS = 600000


def extract_bookmarks(dl):
    bookmarks = []
    for element in dl.find_all(recursive=False):
        if element.name == 'h3':
            folder_name = element.get_text(strip=True)
            next_element = element.find_next_sibling()
            next_dl = next_element if next_element is not None and next_element.name == 'dl' else None
            folder_content = extract_bookmarks(next_dl) if next_dl is not None else []
            bookmarks.append({'fname': folder_name, 'content': folder_content})
        elif element.name == 'a':
            link_name = element.get_text(strip=True)
            link_url = element.get('href', '')
            bookmarks.append({'name': link_name, 'url': link_url})
    return bookmarks


def parse_bookmarks(content):
    # Chrome 导出的 <DT> 和 <p> 不闭合，去掉这些标签边界后 h3 与其 dl 才是同级节点
    normalized = re.sub(r'</?(?:p|dt)(?:\s[^>]*)?>', '', content.lstrip('\ufeff'), flags=re.IGNORECASE)
    soup = BeautifulSoup(normalized, 'html.parser')
    root_dl = soup.find('dl')
    if root_dl is None:
        raise ValueError('未找到 <dl> 列表，请确认输入文件是浏览器导出的书签 HTML')
    return extract_bookmarks(root_dl)


def get_encryption_password():
    env_password = os.environ.get('BOOKMARK_PASSWORD')
    if env_password is not None:
        if not env_password:
            raise ValueError('BOOKMARK_PASSWORD 不能为空')
        return env_password

    first = getpass.getpass('请输入加密密码（输入不回显）: ')
    second = getpass.getpass('请再次输入确认: ')
    if first != second:
        raise ValueError('两次输入的密码不一致')
    return first


def encrypt_bookmarks(bookmarks, password):
    salt = os.urandom(16)
    iv = os.urandom(12)
    key = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, ITERATIONS, dklen=32)
    plaintext = json.dumps(bookmarks, ensure_ascii=False).encode('utf-8')
    encrypted = AESGCM(key).encrypt(iv, plaintext, None)
    return {
        'version': 1,
        'kdf': 'PBKDF2-SHA256',
        'iterations': ITERATIONS,
        'cipher': 'AES-256-GCM',
        'salt': base64.b64encode(salt).decode('ascii'),
        'iv': base64.b64encode(iv).decode('ascii'),
        'data': base64.b64encode(encrypted).decode('ascii'),
    }


def main():
    input_path = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else DEFAULT_INPUT
    output_path = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else DEFAULT_OUTPUT

    try:
        content = input_path.read_text(encoding='utf-8-sig')
        bookmarks = parse_bookmarks(content)
        password = get_encryption_password()
        if len(password) < 12:
            print('警告：密码少于 12 位，密文可被离线暴力破解；建议使用 5 个随机词或 12 位以上复杂密码。', file=sys.stderr)
        payload = encrypt_bookmarks(bookmarks, password)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    except (OSError, ValueError) as error:
        sys.exit(f'生成书签数据失败: {error}')

    print(f'已生成加密书签数据 {output_path}')


if __name__ == '__main__':
    main()
