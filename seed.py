"""داده‌های نمونه: python seed.py
چند کاربر نمونه با عکس‌های گرادیانی، فالو، لایک و کامنت می‌سازد."""
import random

from PIL import Image
from werkzeug.security import generate_password_hash

from app import create_app, db
from app.models import Comment, Like, Post, User

PALETTES = [
    ((240, 148, 51), (188, 24, 136)),
    ((64, 93, 230), (44, 160, 144)),
    ((220, 39, 67), (120, 20, 90)),
    ((242, 100, 25), (255, 200, 55)),
    ((0, 128, 128), (56, 239, 125)),
    ((108, 0, 162), (17, 57, 196)),
]

USERS = [
    ('sara', 'سارا محمدی', 'عکاس طبیعت 🌿 | تهران', 6),
    ('ali_dev', 'علی رضایی', 'برنامه‌نویس فول‌استک 💻', 5),
    ('maryam', 'مریم احمدی', 'طراح تجربه کاربری ✏️', 4),
    ('reza_photo', 'رضا کریمی', 'عکاس خیابانی 📷', 7),
    ('negar', 'نگار سلطانی', 'عاشق سفر و قهوه ☕', 5),
]

CAPTIONS = [
    'غروب امروز فوق‌العاده بود! 🌅',
    'یه روز خوب در کنار دوستان ❤️',
    'از این قاب خیلی خوشم اومد 📷',
    'دنیا از بالای کوه چه زیبا دیده می‌شه 🏔',
    'قهوه صبحگاهی + بارون ☕🌧',
    'خیابون‌های خیس بعد از بارون 🌃',
    'کد زدن با این منظره دیگه لذت داره 💻',
    'سفر بعدی کجا باشه؟ ✈️',
]

COMMENTS = [
    'چه عکس قشنگی! 😍',
    'عالی بود، دمت گرم 👏',
    'کادرش خیلی خوبه!',
    'من هم عاشق اینجور فضاها هستم ✨',
    'واو! 🤩',
]


def make_gradient_image(path, palette, size=(900, 900)):
    c1, c2 = palette
    small = Image.new('RGB', (90, 90))
    for y in range(90):
        ty = y / 89
        for x in range(90):
            tx = x / 89
            r = int(c1[0] + (c2[0] - c1[0]) * ty - (c1[0] - c2[0]) * tx * 0.3)
            g = int(c1[1] + (c2[1] - c1[1]) * ty - (c1[1] - c2[1]) * tx * 0.3)
            b = int(c1[2] + (c2[2] - c1[2]) * ty - (c1[2] - c2[2]) * tx * 0.3)
            small.putpixel((x, y), (max(0, min(255, r)),
                                    max(0, min(255, g)),
                                    max(0, min(255, b))))
    small.resize(size, Image.BICUBIC).save(path, quality=88)


def main():
    app = create_app()
    with app.app_context():
        if User.query.first():
            print('داده‌های نمونه قبلاً ساخته شده‌اند.')
            return

        users = []
        for username, full_name, bio, n_posts in USERS:
            user = User(username=username, email=f'{username}@example.com',
                        full_name=full_name, bio=bio)
            user.password_hash = generate_password_hash('123456')
            user.avatar_file = 'default_avatar.svg'
            db.session.add(user)
            users.append(user)
            print(f'کاربر ساخته شد: {username} / رمز: 123456')

        db.session.commit()

        import os
        from flask import current_app
        upload = current_app.config['UPLOAD_FOLDER']

        all_posts = []
        for i, user in enumerate(users):
            palette = random.choice(PALETTES)
            for j in range(n_posts):
                filename = f'seed_{user.username}_{j}.jpg'
                make_gradient_image(os.path.join(upload, filename), palette)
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

        db.session.commit()
        print('✅ داده‌های نمونه با موفقیت ساخته شد! (python run.py و بعد ورود با sara / 123456)')


if __name__ == '__main__':
    main()
