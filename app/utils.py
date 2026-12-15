import os
import secrets
import time

from flask import current_app
from werkzeug.utils import secure_filename

MAGIC_SIGNATURES = (
    b'\xff\xd8\xff',
    b'\x89PNG\r\n\x1a\n',
    b'GIF8',
)


def allowed_file(filename):
    return '.' in filename and \
        filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']


def _is_valid_image(stream):
    head = stream.read(16)
    stream.seek(0)
    if head.startswith(MAGIC_SIGNATURES):
        return True
    if head[:4] == b'RIFF' and head[8:12] == b'WEBP':
        return True
    return False


def save_image(file_storage):
    if not file_storage or not file_storage.filename or not allowed_file(file_storage.filename):
        return None
    if not _is_valid_image(file_storage.stream):
        return None

    filename = secure_filename(file_storage.filename)
    ext = filename.rsplit('.', 1)[1].lower()
    random_name = f'{secrets.token_hex(12)}_{int(time.time())}.{ext}'

    try:
        file_storage.save(os.path.join(current_app.config['UPLOAD_FOLDER'], random_name))
    except Exception:
        return None

    return random_name


def delete_image(filename):
    if not filename or filename == 'default_avatar.svg':
        return
    path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
    if os.path.exists(path):
        os.remove(path)


def time_ago(value):
    if value is None:
        return ''
    seconds = int((datetime_now_utc() - value).total_seconds())
    if seconds < 60:
        return 'just now'
    minutes = seconds // 60
    if minutes < 60:
        return f'{minutes} minutes ago'
    hours = minutes // 60
    if hours < 24:
        return f'{hours} hours ago'
    days = hours // 24
    if days < 30:
        return f'{days} days ago'
    months = days // 30
    if months < 12:
        return f'{months} months ago'
    years = months // 12
    return f'{years} years ago'


def datetime_now_utc():
    from datetime import datetime
    return datetime.utcnow()
