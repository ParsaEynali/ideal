from flask import (Blueprint, abort, flash, jsonify, redirect, render_template,
                   request, url_for)
from flask_login import current_user, login_required

from sqlalchemy import or_

from app import db
from app.models import Bookmark, Post, User
from app.utils import delete_image, save_image

users_bp = Blueprint('users', __name__)


@users_bp.route('/<username>')
def profile(username):
    user = User.query.filter_by(username=username.lower()).first_or_404()
    posts = user.posts.order_by(Post.created_at.desc()).all()
    active_story = user.active_stories().first()
    return render_template('users/profile.html', user=user, posts=posts,
                           active_story=active_story)


@users_bp.route('/settings', methods=['GET', 'POST'])
@login_required
def edit_profile():
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()[:60]
        bio = request.form.get('bio', '').strip()[:200]
        file = request.files.get('avatar')

        current_user.full_name = full_name
        current_user.bio = bio

        if file and file.filename:
            filename = save_image(file)
            if filename:
                delete_image(current_user.avatar_file)
                current_user.avatar_file = filename
            else:
                flash('Profile picture is not valid; the default one will be used.', 'error')

        db.session.commit()
        flash('Profile updated. ✅', 'success')
        return redirect(url_for('users.profile', username=current_user.username))

    return render_template('users/edit_profile.html')


@users_bp.route('/<username>/follow', methods=['POST'])
@login_required
def follow(username):
    user = User.query.filter_by(username=username.lower()).first_or_404()
    if user == current_user:
        abort(400)

    if current_user.is_following(user):
        current_user.unfollow(user)
        following = False
    else:
        current_user.follow(user)
        following = True
    db.session.commit()

    if request.headers.get('X-Requested-With') == 'fetch':
        return jsonify({'following': following, 'followers_count': user.followers_count})
    return redirect(request.referrer or url_for('users.profile', username=user.username))


@users_bp.route('/<username>/followers')
def followers(username):
    user = User.query.filter_by(username=username.lower()).first_or_404()
    return render_template('users/user_list.html', user=user,
                           users=user.followers.all(), title='Followers')


@users_bp.route('/<username>/following')
def following(username):
    user = User.query.filter_by(username=username.lower()).first_or_404()
    return render_template('users/user_list.html', user=user,
                           users=user.followed.all(), title='Following')


@users_bp.route('/saved')
@login_required
def saved():
    posts = (Post.query.join(Bookmark, Bookmark.post_id == Post.id)
             .filter(Bookmark.user_id == current_user.id)
             .order_by(Post.created_at.desc())
             .all())
    return render_template('users/saved.html', posts=posts)
