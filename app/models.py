from datetime import datetime, timedelta

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app import db

followers = db.Table(
    'followers',
    db.Column('follower_id', db.Integer, db.ForeignKey('user.id'), primary_key=True),
    db.Column('followed_id', db.Integer, db.ForeignKey('user.id'), primary_key=True),
)


class User(UserMixin, db.Model):
    __tablename__ = 'user'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(30), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    full_name = db.Column(db.String(60), default='')
    bio = db.Column(db.String(200), default='')
    avatar_file = db.Column(db.String(120), default='default_avatar.svg')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    posts = db.relationship('Post', backref='author', lazy='dynamic',
                            cascade='all, delete-orphan')
    comments = db.relationship('Comment', backref='author', lazy='dynamic',
                               cascade='all, delete-orphan')

    followed = db.relationship(
        'User', secondary=followers,
        primaryjoin=(followers.c.follower_id == id),
        secondaryjoin=(followers.c.followed_id == id),
        backref=db.backref('followers', lazy='dynamic'),
        lazy='dynamic')

    likes = db.relationship('Like', backref='user', lazy='dynamic',
                            cascade='all, delete-orphan')
    stories = db.relationship('Story', backref='author', lazy='dynamic',
                              cascade='all, delete-orphan')
    bookmarks = db.relationship('Bookmark', backref='user', lazy='dynamic',
                                cascade='all, delete-orphan')
    sent_messages = db.relationship('Message', backref='sender', lazy='dynamic',
                                    foreign_keys='Message.sender_id',
                                    cascade='all, delete-orphan')
    received_messages = db.relationship('Message', backref='recipient', lazy='dynamic',
                                        foreign_keys='Message.recipient_id',
                                        cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def follow(self, user):
        if user is not None and not self.is_following(user) and user != self:
            self.followed.append(user)

    def unfollow(self, user):
        if user is not None and self.is_following(user):
            self.followed.remove(user)

    def is_following(self, user):
        return self.followed.filter(followers.c.followed_id == user.id).count() > 0

    @property
    def followers_count(self):
        return self.followers.count()

    @property
    def following_count(self):
        return self.followed.count()

    @property
    def posts_count(self):
        return self.posts.count()

    def active_stories(self):
        cutoff = datetime.utcnow() - timedelta(hours=24)
        return (self.stories.filter(Story.created_at > cutoff)
                .order_by(Story.created_at.asc()))


class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    image_file = db.Column(db.String(120), nullable=False)
    media_type = db.Column(db.String(10), default='image')
    caption = db.Column(db.String(500), default='')
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    comments = db.relationship('Comment', backref='post', lazy='dynamic',
                               cascade='all, delete-orphan')
    likes = db.relationship('Like', backref='post', lazy='dynamic',
                            cascade='all, delete-orphan')

    @property
    def likes_count(self):
        return self.likes.count()

    @property
    def comments_count(self):
        return self.comments.count()

    def is_liked_by(self, user):
        if user is None or not user.is_authenticated:
            return False
        return self.likes.filter_by(user_id=user.id).count() > 0

    def is_saved_by(self, user):
        if user is None or not user.is_authenticated:
            return False
        return self.bookmarks.filter_by(user_id=user.id).count() > 0


class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.String(300), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Like(db.Model):
    __table_args__ = (db.UniqueConstraint('user_id', 'post_id', name='unique_like'),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Story(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    image_file = db.Column(db.String(120), nullable=False)
    caption = db.Column(db.String(200), default='')
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    views = db.relationship('StoryView', backref='story', lazy='dynamic',
                            cascade='all, delete-orphan')

    @property
    def is_expired(self):
        return datetime.utcnow() - self.created_at > timedelta(hours=24)

    @property
    def views_count(self):
        return self.views.count()

    def is_viewed_by(self, user):
        if user is None or not user.is_authenticated:
            return False
        return self.views.filter_by(user_id=user.id).count() > 0


class StoryView(db.Model):
    __table_args__ = (db.UniqueConstraint('user_id', 'story_id', name='unique_story_view'),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    story_id = db.Column(db.Integer, db.ForeignKey('story.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Bookmark(db.Model):
    __table_args__ = (db.UniqueConstraint('user_id', 'post_id', name='unique_bookmark'),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    post = db.relationship('Post', backref=db.backref('bookmarks', lazy='dynamic'))


class Message(db.Model):
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    recipient_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)

    id = db.Column(db.Integer, primary_key=True)
    body = db.Column(db.String(1000), nullable=False)
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    def other_user_id(self, me_id):
        return self.recipient_id if self.sender_id == me_id else self.sender_id
