import re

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
            errors.append('نام کاربری باید بین ۳ تا ۳۰ کاراکتر و فقط شامل حروف، اعداد، نقطه یا زیرخط باشد.')
        if not EMAIL_RE.match(email):
            errors.append('ایمیل معتبر نیست.')
        if len(password) < 6:
            errors.append('رمز عبور باید حداقل ۶ کاراکتر باشد.')
        if password != confirm:
            errors.append('تکرار رمز عبور با رمز عبور یکسان نیست.')

        if not errors:
            if User.query.filter_by(username=username).first():
                errors.append('این نام کاربری قبلاً استفاده شده است.')
            elif User.query.filter_by(email=email).first():
                errors.append('این ایمیل قبلاً ثبت شده است.')

        if errors:
            for error in errors:
                flash(error, 'error')
        else:
            user = User(username=username, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash('خوش آمدید! حساب شما با موفقیت ساخته شد. 🎉', 'success')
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
            flash('نام کاربری/ایمیل یا رمز عبور اشتباه است.', 'error')
        else:
            login_user(user, remember=request.form.get('remember'))
            next_page = request.args.get('next')
            if next_page and not next_page.startswith('/'):
                next_page = None
            return redirect(next_page or url_for('main.index'))

    return render_template('auth/login.html')


@auth_bp.route('/logout')
@login_required
def logout():
    current_app.logger.info(f'User {current_user.username} logged out')
    logout_user()
    flash('با موفقیت خارج شدید.', 'success')
    return redirect(url_for('auth.login'))
