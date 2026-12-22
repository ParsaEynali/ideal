import re
from urllib.parse import urlsplit

from flask import (Blueprint, current_app, flash, redirect, render_template,
                   request, url_for)
from flask_login import current_user, login_required, login_user, logout_user

from app import db
from app.models import User

auth_bp = Blueprint('auth', __name__)

USERNAME_RE = re.compile(r'^[a-zA-Z0-9_.]+$')
EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip().lower()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')

        errors = []
        if not (3 <= len(username) <= 30) or not USERNAME_RE.match(username):
            errors.append('Username must be 3-30 characters and contain only letters, numbers, dots or underscores.')
        if not EMAIL_RE.match(email):
            errors.append('Email address is not valid.')
        if len(password) < 6:
            errors.append('Password must be at least 6 characters.')
        if password != confirm:
            errors.append('Password confirmation does not match.')

        if not errors:
            if User.query.filter_by(username=username).first():
                errors.append('This username is already taken.')
            elif User.query.filter_by(email=email).first():
                errors.append('This email is already registered.')

        if errors:
            for error in errors:
                flash(error, 'error')
        else:
            user = User(username=username, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash('Welcome! Your account has been created. 🎉', 'success')
            return redirect(url_for('users.profile', username=user.username))

    return render_template('auth/register.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        identifier = request.form.get('username', '').strip().lower()
        password = request.form.get('password', '')

        user = User.query.filter((User.username == identifier) |
                                 (User.email == identifier)).first()

        if user is None or not user.check_password(password):
            flash('Incorrect username/email or password.', 'error')
        else:
            login_user(user, remember=request.form.get('remember'))
            next_page = request.args.get('next')
            if next_page:
                target = urlsplit(next_page)
                if target.scheme or target.netloc or not next_page.startswith('/') or next_page.startswith('//'):
                    next_page = None
            return redirect(next_page or url_for('main.index'))

    return render_template('auth/login.html')


@auth_bp.route('/logout')
@login_required
def logout():
    current_app.logger.info(f'User {current_user.username} logged out')
    logout_user()
    flash('You have been logged out.', 'success')
    return redirect(url_for('auth.login'))
