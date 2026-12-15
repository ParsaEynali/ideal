# Fotogram 📸

An Instagram-style photo-sharing social network built with **Flask** and **SQLAlchemy** — with a modern, clean design.

## ✨ Features

- 🔐 Sign-up and login with secure password hashing (Werkzeug) + CSRF protection
- 📸 Publish photo posts with captions (file validation, drag-and-drop upload support)
- 🫧 Stories that disappear after 24 hours, with a story bar, full-screen viewer, progress bars and view tracking
- ❤️ AJAX likes (no page reload)
- 💬 Commenting and comment deletion
- 🧑‍🤝‍🧑 Follow / unfollow and a personal feed from the people you follow
- 🌍 Explore page + user search
- 👤 Profiles with avatar, bio and stats (posts / followers / following)
- 📱 Fully responsive design (mobile and desktop)

## 🚀 Getting started

```bash
pip install -r requirements.txt
python seed.py      # (optional) create sample users and posts
python run.py
```

Then open in your browser: `http://127.0.0.1:5000`

### Sample accounts (after running the seed script)

| Username    | Password |
|-------------|----------|
| `sara`      | `123456` |
| `ali_dev`   | `123456` |
| `maryam`    | `123456` |
| `reza_photo`| `123456` |
| `negar`     | `123456` |

## 🧪 Tests

```bash
python smoke_test.py
```

24 automated checks covering the whole flow (registration, login, likes, comments, follows, uploads, stories, permissions and more).

## 🗂 Project structure

```
├── run.py                  # Entry point
├── config.py               # Configuration
├── seed.py                 # Sample data
├── smoke_test.py           # Smoke tests
└── app/
    ├── __init__.py         # App factory + blueprints
    ├── models.py           # User, Post, Comment, Like, Story, followers
    ├── utils.py            # Image save/delete, relative time filter
    ├── routes/
    │   ├── auth.py         # Register / login / logout
    │   ├── main.py         # Feed / explore / search
    │   ├── posts.py        # Posts, likes, comments (AJAX)
    │   ├── stories.py      # Stories: create, viewer, views, delete
    │   └── users.py        # Profile, edit, follow
    ├── templates/          # Jinja templates
    └── static/             # CSS, JS and uploads
```

## ⚙️ Configuration

- Database: SQLite at `instance/fotogram.db` (changeable via `DATABASE_URL`)
- Secret key: set the `SECRET_KEY` environment variable in production
- Max image size: 8 MB (in `config.py`)

Built with Flask, Flask-SQLAlchemy, Flask-Login and Flask-WTF 💙
