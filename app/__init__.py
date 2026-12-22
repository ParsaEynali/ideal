import os

from flask import Flask, session
from flask_login import LoginManager, current_user
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect

from config import Config

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(os.path.join(os.path.dirname(__file__), '..', 'instance'), exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'warning'

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    from app.routes.auth import auth_bp
    from app.routes.main import main_bp
    from app.routes.messages import messages_bp
    from app.routes.posts import posts_bp
    from app.routes.stories import stories_bp
    from app.routes.users import users_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(posts_bp)
    app.register_blueprint(stories_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(messages_bp)

    from app.utils import linkify_hashtags, time_ago
    from app.translations import LANGUAGES, translate
    app.jinja_env.filters['timeago'] = time_ago
    app.jinja_env.filters['hashtags'] = linkify_hashtags
    app.jinja_env.globals['_'] = lambda message: translate(session.get('language', 'en'), message)

    @app.context_processor
    def inject_global_context():
        language = session.get('language', 'en')
        unread = 0
        if current_user.is_authenticated:
            from app.routes.messages import unread_count_for
            unread = unread_count_for(current_user)
        return {
            'unread_messages_count': unread,
            'current_language': language,
            'available_languages': LANGUAGES,
            'text_direction': 'rtl' if language == 'fa' else 'ltr',
        }

    with app.app_context():
        db.create_all()

    return app
