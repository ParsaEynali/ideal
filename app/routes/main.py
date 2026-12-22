from flask import Blueprint, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required

from app.models import Post, User
from app.utils import extract_hashtags
from app.translations import LANGUAGES

main_bp = Blueprint('main', __name__)


@main_bp.route('/language', methods=['POST'])
def set_language():
    language = request.form.get('language', 'en')
    if language not in LANGUAGES:
        language = 'en'
    session['language'] = language
    target = request.referrer
    if not target or not target.startswith(request.host_url):
        target = url_for('main.index')
    return redirect(target)


def all_hashtags():
    counts = {}
    for (caption,) in Post.query.with_entities(Post.caption).all():
        for tag in extract_hashtags(caption):
            counts[tag] = counts.get(tag, 0) + 1
    return counts


@main_bp.route('/')
def index():
    if not current_user.is_authenticated:
        return render_template('main/landing.html')
    followed_ids = [u.id for u in current_user.followed]
    followed_ids.append(current_user.id)
    page = request.args.get('page', 1, type=int)
    posts = (Post.query.filter(Post.user_id.in_(followed_ids))
             .order_by(Post.created_at.desc())
             .paginate(page=page, per_page=10, error_out=False))
    suggestions = (User.query.filter(User.id.notin_(followed_ids))
                   .order_by(User.id.desc()).limit(5).all())
    my_stories = current_user.active_stories().all()
    story_users = []
    for followed_user in current_user.followed:
        stories = followed_user.active_stories().all()
        if stories:
            story_users.append({
                'user': followed_user, 'stories': stories,
                'seen': all(story.is_viewed_by(current_user) for story in stories),
            })
    story_users.sort(key=lambda item: item['stories'][-1].created_at, reverse=True)
    return render_template('main/feed.html', posts=posts.items, suggestions=suggestions,
                           page=page, has_next=posts.has_next,
                           my_stories=my_stories, story_users=story_users)


@main_bp.route('/explore')
@login_required
def explore():
    page = request.args.get('page', 1, type=int)
    posts = (Post.query.order_by(Post.created_at.desc())
             .paginate(page=page, per_page=12, error_out=False))
    return render_template('main/explore.html', posts=posts.items,
                           page=page, has_next=posts.has_next)


@main_bp.route('/search')
def search():
    query = request.args.get('q', '').strip().lstrip('#').strip().lower()
    users, posts, hashtags = [], [], []
    if query:
        users = User.query.filter(User.username.ilike(f'%{query}%') |
                                  User.full_name.ilike(f'%{query}%')).limit(20).all()
        posts = (Post.query.filter(Post.caption.ilike(f'%{query}%'))
                 .order_by(Post.created_at.desc()).limit(12).all())
        hashtags = [(tag, count) for tag, count in all_hashtags().items() if query in tag]
        hashtags.sort(key=lambda item: item[1], reverse=True)
        hashtags = hashtags[:10]
    else:
        hashtags = sorted(all_hashtags().items(), key=lambda item: item[1],
                          reverse=True)[:8]
    return render_template('main/search.html', query=query, users=users,
                           posts=posts, hashtags=hashtags)


@main_bp.route('/hashtag/<tag>')
def hashtag(tag):
    tag = tag.lower().strip()
    matching = [post for post in Post.query.order_by(Post.created_at.desc()).all()
                if tag in extract_hashtags(post.caption)]
    counts = all_hashtags()
    related = [(name, count) for name, count in counts.items() if name != tag]
    related.sort(key=lambda item: item[1], reverse=True)
    return render_template('main/hashtag.html', tag=tag, posts=matching,
                           post_count=len(matching), related=related[:6])
