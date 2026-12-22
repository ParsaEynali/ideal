from flask import (Blueprint, abort, flash, jsonify, redirect, render_template,
                   request, url_for)
from flask_login import current_user, login_required

from app import db
from app.models import Story, StoryView, User
from app.utils import delete_image, save_image

stories_bp = Blueprint('stories', __name__)


@stories_bp.route('/stories/new', methods=['GET', 'POST'])
@login_required
def new_story():
    if request.method == 'POST':
        file = request.files.get('image')
        caption = request.form.get('caption', '').strip()[:200]

        filename = save_image(file, max_bytes=8 * 1024 * 1024)
        if filename is None:
            flash('Please choose a valid image (PNG, JPG, GIF or WEBP, up to 8 MB).', 'error')
            return render_template('stories/new_story.html')

        story = Story(image_file=filename, caption=caption, author=current_user)
        db.session.add(story)
        db.session.commit()
        flash('Your story has been published! 📸', 'success')
        return redirect(url_for('stories.viewer', user_id=current_user.id))

    return render_template('stories/new_story.html')


@stories_bp.route('/stories/user/<int:user_id>')
@login_required
def viewer(user_id):
    story_user = User.query.get_or_404(user_id)
    stories = story_user.active_stories().all()
    if not stories:
        abort(404)
    return render_template('stories/viewer.html', story_user=story_user, stories=stories)


@stories_bp.route('/story/<int:story_id>/view', methods=['POST'])
@login_required
def view_story(story_id):
    story = Story.query.get_or_404(story_id)
    if story.is_expired:
        abort(404)
    if not story.is_viewed_by(current_user):
        db.session.add(StoryView(user_id=current_user.id, story_id=story.id))
        db.session.commit()
    return jsonify({'views_count': story.views_count})


@stories_bp.route('/story/<int:story_id>/delete', methods=['POST'])
@login_required
def delete_story(story_id):
    story = Story.query.get_or_404(story_id)
    if story.author != current_user:
        abort(403)
    delete_image(story.image_file)
    db.session.delete(story)
    db.session.commit()
    flash('Story deleted.', 'success')
    return redirect(url_for('main.index'))
