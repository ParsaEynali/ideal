import os
import re
import secrets
import time

from flask import current_app
from markupsafe import Markup, escape
from werkzeug.utils import secure_filename

IMAGE_SIGNATURES = {
    'jpg': (b'\xff\xd8\xff',),
    'jpeg': (b'\xff\xd8\xff',),
    'png': (b'\x89PNG\r\n\x1a\n',),
    'gif': (b'GIF87a', b'GIF89a'),
    'webp': (b'RIFF',),
}
VIDEO_EXTENSIONS = {'mp4', 'webm', 'mov'}
HASHTAG_RE = re.compile(r'#(\w+)')


def allowed_file(filename):
    return bool(filename and '.' in filename and
                filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS'])


def _valid_media_signature(stream, extension, allow_video):
    head = stream.read(32)
    stream.seek(0)

    if extension in IMAGE_SIGNATURES:
        if extension == 'webp':
            return head[:4] == b'RIFF' and head[8:12] == b'WEBP'
        return any(head.startswith(signature) for signature in IMAGE_SIGNATURES[extension])

    if allow_video and extension in {'mp4', 'mov'}:
        return len(head) >= 12 and head[4:8] == b'ftyp'
    if allow_video and extension == 'webm':
        return head.startswith(b'\x1a\x45\xdf\xa3')
    return False


def is_video_file(filename):
    return bool(filename and '.' in filename and
                filename.rsplit('.', 1)[1].lower() in VIDEO_EXTENSIONS)


def extract_hashtags(text):
    if not text:
        return []
    return sorted({match.group(1).lower() for match in HASHTAG_RE.finditer(text)})


def linkify_hashtags(value):
    def replace(match):
        tag = match.group(1)
        url = f'/hashtag/{tag.lower()}'
        return Markup(f'<a class="hashtag" href="{url}">#{tag}</a>')

    return Markup(HASHTAG_RE.sub(replace, str(escape(value))))


def save_image(file_storage, *, allow_video=False, max_bytes=None):
    if not file_storage or not file_storage.filename or not allowed_file(file_storage.filename):
        return None

    filename = secure_filename(file_storage.filename)
    if not filename or '.' not in filename:
        return None
    extension = filename.rsplit('.', 1)[1].lower()
    if is_video_file(filename) and not allow_video:
        return None

    limit = max_bytes or current_app.config['MAX_CONTENT_LENGTH']
    try:
        file_storage.stream.seek(0, os.SEEK_END)
        size = file_storage.stream.tell()
        file_storage.stream.seek(0)
    except (AttributeError, OSError):
        return None
    if size <= 0 or size > limit:
        return None

    if not _valid_media_signature(file_storage.stream, extension, allow_video):
        return None

    upload_folder = current_app.config['UPLOAD_FOLDER']
    os.makedirs(upload_folder, exist_ok=True)
    random_name = f'{secrets.token_hex(16)}_{int(time.time())}.{extension}'
    destination = os.path.join(upload_folder, random_name)

    try:
        file_storage.save(destination)
    except OSError:
        try:
            if os.path.exists(destination):
                os.remove(destination)
        except OSError:
            current_app.logger.exception('Could not clean up failed upload')
        return None

    return random_name


def delete_image(filename):
    if not filename or filename == 'default_avatar.svg':
        return
    safe_name = os.path.basename(filename)
    if safe_name != filename:
        current_app.logger.warning('Rejected unsafe upload filename during deletion')
        return
    path = os.path.join(current_app.config['UPLOAD_FOLDER'], safe_name)
    try:
        if os.path.isfile(path):
            os.remove(path)
    except OSError:
        current_app.logger.exception('Could not delete uploaded media: %s', safe_name)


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
