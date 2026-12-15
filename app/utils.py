import os
import secrets
import time

from PIL import Image
from flask import current_app
from werkzeug.utils import secure_filename


def allowed_file(filename):
    return '.' in filename and \
        filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']


def save_image(file_storage, max_size=1080):
    if not file_storage or not file_storage.filename or not allowed_file(file_storage.filename):
        return None

    filename = secure_filename(file_storage.filename)
    ext = filename.rsplit('.', 1)[1].lower()
    random_name = f'{secrets.token_hex(12)}_{int(time.time())}.{ext}'
    path = os.path.join(current_app.config['UPLOAD_FOLDER'], random_name)

    try:
        image = Image.open(file_storage.stream)
        image = image.convert('RGB') if ext in ('jpg', 'jpeg', 'webp') else image
        if image.width > max_size or image.height > max_size:
            image.thumbnail((max_size, max_size))
        image.save(path)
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
        return 'همین حالا'
    minutes = seconds // 60
    if minutes < 60:
        return f'{minutes} دقیقه پیش'
    hours = minutes // 60
    if hours < 24:
        return f'{hours} ساعت پیش'
    days = hours // 24
    if days < 30:
        return f'{days} روز پیش'
    months = days // 30
    if months < 12:
        return f'{months} ماه پیش'
    years = months // 12
    return f'{years} سال پیش'


def datetime_now_utc():
    from datetime import datetime
    return datetime.utcnow()
