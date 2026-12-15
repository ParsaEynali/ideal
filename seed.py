"""Sample data: python seed.py
Creates a few sample users with gradient SVG photos, follows, likes and comments."""
import random

from werkzeug.security import generate_password_hash

from app import create_app, db
from app.models import Comment, Like, Message, Post, Story, User

PALETTES = [
    ((240, 148, 51), (188, 24, 136)),
    ((64, 93, 230), (44, 160, 144)),
    ((220, 39, 67), (120, 20, 90)),
    ((242, 100, 25), (255, 200, 55)),
    ((0, 128, 128), (56, 239, 125)),
    ((108, 0, 162), (17, 57, 196)),
]

USERS = [
    ('sara', 'Sara Mohammadi', 'Nature photographer 🌿 | Tehran', 6),
    ('ali_dev', 'Ali Rezaei', 'Full-stack developer 💻', 5),
    ('maryam', 'Maryam Ahmadi', 'UX designer ✏️', 4),
    ('reza_photo', 'Reza Karimi', 'Street photographer 📷', 7),
    ('negar', 'Negar Soltani', 'Travel and coffee lover ☕', 5),
]

CAPTIONS = [
    "Today's sunset was incredible! 🌅 #sunset #goldenhour",
    'A good day with friends ❤️ #friends #goodvibes',
    'I really love this shot 📷 #photography',
    'The view from the top of the mountain is stunning 🏔 #nature #hiking',
    'Morning coffee + rain ☕🌧 #coffee #rainyday',
    'Rain-washed streets at night 🌃 #nightlife #citylights',
    'Coding with this view never gets old 💻 #coding #devlife',
    'Where should the next trip be? ✈️ #travel #wanderlust',
]

COMMENTS = [
    'What a beautiful photo! 😍',
    'Awesome, well done 👏',
    'Great framing!',
    'I love vibes like this too ✨',
    'Wow! 🤩',
]

STORY_CAPTIONS = [
    'Behind the scenes today 🎬',
    'Mood of the day ✨',
    'Can\'t get enough of this place 🌅',
    'Quick snapshot 📸',
]


def make_gradient_svg(path, palette, size=(900, 900)):
    c1, c2 = palette
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{size[0]}" height="{size[1]}" viewBox="0 0 {size[0]} {size[1]}">
  <defs>
    <linearGradient id="g" x1="0" y1="1" x2="1" y2="0">
      <stop offset="0" stop-color="rgb{c1}"/>
      <stop offset="1" stop-color="rgb{c2}"/>
    </linearGradient>
  </defs>
  <rect width="{size[0]}" height="{size[1]}" fill="url(#g)"/>
  <circle cx="{size[0] * 0.5}" cy="{size[1] * 0.42}" r="{size[0] * 0.28}" fill="rgba(255,255,255,0.16)"/>
  <circle cx="{size[0] * 0.5}" cy="{size[1] * 0.42}" r="{size[0] * 0.19}" fill="rgba(255,255,255,0.12)"/>
</svg>
'''
    with open(path, 'w', encoding='utf-8') as f:
        f.write(svg)


def main():
    app = create_app()
    with app.app_context():
        if User.query.first():
            print('Sample data already exists.')
            return

        users = []
        for username, full_name, bio, n_posts in USERS:
            user = User(username=username, email=f'{username}@example.com',
                        full_name=full_name, bio=bio)
            user.password_hash = generate_password_hash('123456')
            user.avatar_file = 'default_avatar.svg'
            db.session.add(user)
            users.append(user)
            print(f'Created user: {username} / password: 123456')

        db.session.commit()

        import os
        from flask import current_app
        upload = current_app.config['UPLOAD_FOLDER']

        all_posts = []
        for i, user in enumerate(users):
            palette = random.choice(PALETTES)
            for j in range(n_posts):
                filename = f'seed_{user.username}_{j}.svg'
                make_gradient_svg(os.path.join(upload, filename), palette)
                post = Post(image_file=filename, caption=random.choice(CAPTIONS),
                            author=user)
                db.session.add(post)
                all_posts.append(post)
            db.session.commit()

        for user in users:
            others = [u for u in users if u != user]
            for target in random.sample(others, k=random.randint(2, len(others))):
                user.follow(target)

        for post in all_posts:
            for user in random.sample(users, k=random.randint(1, len(users))):
                if random.random() < 0.7:
                    db.session.add(Like(user_id=user.id, post_id=post.id))
            for user in random.sample(users, k=random.randint(0, 3)):
                if random.random() < 0.5:
                    db.session.add(Comment(content=random.choice(COMMENTS),
                                           user_id=user.id, post_id=post.id))

        n_stories = 0
        for user in users:
            if random.random() < 0.8:
                palette = random.choice(PALETTES)
                for j in range(random.randint(1, 2)):
                    filename = f'story_{user.username}_{j}.svg'
                    make_gradient_svg(os.path.join(upload, filename), palette)
                    db.session.add(Story(image_file=filename,
                                         caption=random.choice(STORY_CAPTIONS),
                                         author=user))
                    n_stories += 1
        dm_pairs = [(users[1], users[0], 'Hey! Loved your last post 🔥'),
                    (users[0], users[1], 'Thanks!! More coming this weekend 😄'),
                    (users[3], users[0], 'Coffee sometime this week? ☕')]
        for sender, recipient, body in dm_pairs:
            db.session.add(Message(sender_id=sender.id, recipient_id=recipient.id, body=body))
        db.session.commit()
        print(f'✅ Sample data created successfully! ({n_stories} stories) '
              '(run python run.py, then log in with sara / 123456)')


if __name__ == '__main__':
    main()
