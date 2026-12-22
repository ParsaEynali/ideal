from flask import (Blueprint, abort, flash, jsonify, redirect, render_template,
                   request, url_for)
from flask_login import current_user, login_required

from app import db
from app.models import Bookmark, Comment, Like, Post
from app.utils import delete_image, is_video_file, save_image

posts_bp = Blueprint('posts', __name__)


@posts_bp.route('/new', methods=['GET', 'POST'])
@login_required
def new_post():
    if request.method == 'POST':
        file = request.files.get('image')
        caption = request.form.get('caption', '').strip()

        filename = save_image(file, allow_video=True)
        if filename is None:
            flash('Please choose a valid photo or video (PNG, JPG, GIF, WEBP, MP4, WEBM or MOV, up to 64 MB).', 'error')
            return render_template('posts/new_post.html')

        media_type = 'video' if is_video_file(file.filename) else 'image'
        post = Post(image_file=filename, media_type=media_type, caption=caption[:500],
                    author=current_user)
        db.session.add(post)
        db.session.commit()
        flash('Your post has been published! ✨', 'success')
        return redirect(url_for('posts.post_detail', post_id=post.id))

    return render_template('posts/new_post.html')


@posts_bp.route('/post/<int:post_id>')
def post_detail(post_id):
    post = Post.query.get_or_404(post_id)
    comments = post.comments.order_by(Comment.created_at.asc()).all()
    return render_template('posts/post_detail.html', post=post, comments=comments)


@posts_bp.route('/post/<int:post_id>/like', methods=['POST'])
@login_required
def like_post(post_id):
    post = Post.query.get_or_404(post_id)
    existing = Like.query.filter_by(user_id=current_user.id, post_id=post.id).first()

    if existing:
        db.session.delete(existing)
        liked = False
    else:
        db.session.add(Like(user_id=current_user.id, post_id=post.id))
        liked = True

    db.session.commit()
    if request.headers.get('X-Requested-With') == 'fetch':
        return jsonify({'liked': liked, 'likes_count': post.likes_count})
    return redirect(request.referrer or url_for('posts.post_detail', post_id=post.id))


@posts_bp.route('/post/<int:post_id>/comment', methods=['POST'])
@login_required
def comment_post(post_id):
    post = Post.query.get_or_404(post_id)
    content = request.form.get('content', '').strip()

    if content:
        comment = Comment(content=content[:300], author=current_user, post_id=post.id)
        db.session.add(comment)
        db.session.commit()

        if request.headers.get('X-Requested-With') == 'fetch':
            return jsonify({
                'id': comment.id,
                'username': current_user.username,
                'content': comment.content,
                'created_at': comment.created_at.strftime('%Y-%m-%d'),
                'comments_count': post.comments_count,
            })
    return redirect(request.referrer or url_for('posts.post_detail', post_id=post.id))


@posts_bp.route('/comment/<int:comment_id>/delete', methods=['POST'])
@login_required
def delete_comment(comment_id):
    comment = Comment.query.get_or_404(comment_id)
    if comment.user_id != current_user.id and comment.post.author != current_user:
        abort(403)
    post_id = comment.post_id
    db.session.delete(comment)
    db.session.commit()
    return redirect(request.referrer or url_for('posts.post_detail', post_id=post_id))


@posts_bp.route('/post/<int:post_id>/delete', methods=['POST'])
@login_required
def delete_post(post_id):
    post = Post.query.get_or_404(post_id)
    if post.author != current_user:
        abort(403)
    delete_image(post.image_file)
    username = current_user.username
    db.session.delete(post)
    db.session.commit()
    flash('Post deleted.', 'success')
    return redirect(url_for('users.profile', username=username))


@posts_bp.route('/post/<int:post_id>/save', methods=['POST'])
@login_required
def save_post(post_id):
    post = Post.query.get_or_404(post_id)
    existing = Bookmark.query.filter_by(user_id=current_user.id, post_id=post.id).first()

    if existing:
        db.session.delete(existing)
        saved = False
    else:
        db.session.add(Bookmark(user_id=current_user.id, post_id=post.id))
        saved = True

    db.session.commit()
    if request.headers.get('X-Requested-With') == 'fetch':
        return jsonify({'saved': saved})
    return redirect(request.referrer or url_for('posts.post_detail', post_id=post.id))
