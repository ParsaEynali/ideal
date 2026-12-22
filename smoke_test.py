import base64
import io
import re

from app import create_app



def main():
    app = create_app()
    client = app.test_client()
    
    ok = True
    
    
    def check(name, condition, extra=''):
        nonlocal ok
        status = '✅' if condition else '❌'
        if not condition:
            ok = False
        print(f'{status} {name} {extra}')
    
    
    def csrf_of(html):
        match = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html)
        return match.group(1) if match else None
    
    
    # 1. guest landing
    r = client.get('/')
    check('landing page (guest)', r.status_code == 200 and 'Share your world' in r.get_data(as_text=True))
    
    # 2. login
    r = client.get('/login')
    token = csrf_of(r.get_data(as_text=True))
    r = client.post('/login', data={'csrf_token': token, 'username': 'sara', 'password': '123456'},
                    follow_redirects=True)
    feed = r.get_data(as_text=True)
    check('login sara', r.status_code == 200 and 'post-card' in feed)
    
    # 3. feed content
    posts = feed.count('post-card')
    check('feed shows posts', posts > 0, f'({posts} cards)')
    
    # 4. like via AJAX (toggle twice and verify both flips, order-independent)
    ajax_headers = {'X-Requested-With': 'fetch', 'X-CSRFToken': token}
    r = client.post('/post/1/like', headers=ajax_headers)
    first = r.get_json()
    r = client.post('/post/1/like', headers=ajax_headers)
    second = r.get_json()
    check('like toggle works', first and second and first['liked'] is not second['liked']
          and abs(first['likes_count'] - second['likes_count']) == 1)
    
    # 5. comment via AJAX
    r = client.post('/post/1/comment', data={'content': 'test comment'}, headers=ajax_headers)
    check('comment added', r.get_json() and 'test comment' in r.get_json()['content'])
    
    # 6. follow via AJAX (toggle, then restore)
    r = client.post('/negar/follow', headers=ajax_headers)
    first_state = r.get_json()['following']
    check('follow toggle works', first_state is True or first_state is False)
    client.post('/negar/follow', headers=ajax_headers)  # restore previous state
    
    # 7. upload post (a real 1x1 PNG, no Pillow needed)
    PNG_1PX = base64.b64decode(
        'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==')
    img = io.BytesIO(PNG_1PX)
    r = client.get('/new')
    token2 = csrf_of(r.get_data(as_text=True))
    r = client.post('/new', data={'image': (img, 'test.png'), 'caption': 'test upload',
                                  'csrf_token': token2},
                    content_type='multipart/form-data', follow_redirects=True)
    check('upload new post', r.status_code == 200 and 'test upload' in r.get_data(as_text=True))
    
    # 8. other pages
    for path, needle in [('/explore', 'posts-grid'), ('/search?q=ali', 'ali_dev'),
                         ('/sara', 'profile-stats'), ('/sara/followers', 'page-title'),
                         ('/post/1', 'comments'), ('/settings', 'Edit profile')]:
        r = client.get(path)
        check(f'GET {path}', r.status_code == 200 and needle in r.get_data(as_text=True))
    
    # 9. stories: bar on feed, create, viewer, view tracking
    r = client.get('/')
    check('feed shows story bar', r.status_code == 200 and 'story-bar' in r.get_data(as_text=True))
    
    r = client.get('/stories/new')
    token_s = csrf_of(r.get_data(as_text=True))
    r = client.post('/stories/new', data={'image': (io.BytesIO(PNG_1PX), 'story.png'),
                                          'caption': 'test story', 'csrf_token': token_s},
                    content_type='multipart/form-data', follow_redirects=True)
    check('create story', r.status_code == 200 and 'story-slide' in r.get_data(as_text=True))
    
    with app.app_context():
        from app.models import Story, User
        sara = User.query.filter_by(username='sara').first()
        sara_id = sara.id
        story_id = sara.active_stories().first().id
    
    r = client.post(f'/story/{story_id}/view', headers=ajax_headers)
    check('story view recorded', r.get_json() and r.get_json()['views_count'] == 1)
    
    r = client.get(f'/stories/user/{sara_id}')
    check('story viewer page', r.status_code == 200 and 'story-progress-seg' in r.get_data(as_text=True))
    
    # 9b. bookmarks: toggle save, saved page, unsave
    r = client.post('/post/1/save', headers=ajax_headers)
    check('bookmark toggle on', r.get_json() and r.get_json()['saved'] is True)
    r = client.post('/post/1/save', headers=ajax_headers)
    check('bookmark toggle off', r.get_json() and r.get_json()['saved'] is False)
    client.post('/post/1/save', headers=ajax_headers)
    r = client.get('/saved')
    check('saved page shows bookmark', r.status_code == 200 and 'posts-grid' in r.get_data(as_text=True))
    
    # 9c. hashtags and search
    r = client.get('/hashtag/sunset')
    check('hashtag page', r.status_code == 200 and '#sunset' in r.get_data(as_text=True))
    r = client.get('/search?q=sunset')
    check('search finds hashtags and posts', r.status_code == 200 and 'hashtag-chip' in r.get_data(as_text=True))
    r = client.get('/search?q=ali')
    check('search finds users', r.status_code == 200 and 'ali_dev' in r.get_data(as_text=True))
    
    # 9d. video upload (minimal mp4 header passes magic-byte validation)
    FAKE_MP4 = b'\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom'
    r = client.get('/new')
    token_v = csrf_of(r.get_data(as_text=True))
    r = client.post('/new', data={'image': (io.BytesIO(FAKE_MP4), 'clip.mp4'),
                                  'caption': 'video post test', 'csrf_token': token_v},
                    content_type='multipart/form-data', follow_redirects=True)
    check('video post upload', r.status_code == 200 and '<video' in r.get_data(as_text=True))
    
    # 9e. direct messages: send, inbox, thread, unread badge
    r = client.post('/messages/ali_dev/send', headers=ajax_headers,
                    data={'body': 'hey ali, love your posts!'})
    check('dm send', r.get_json() and r.get_json()['mine'] is True)
    r = client.get('/messages')
    check('dm inbox shows conversation', r.status_code == 200 and 'ali_dev' in r.get_data(as_text=True))
    r = client.get('/messages/ali_dev')
    check('dm thread shows messages', r.status_code == 200 and 'hey ali, love your posts!' in r.get_data(as_text=True))
    
    # 10. guest cannot like (logout first, redirect to login)
    client.get('/logout')
    r = client.post('/post/1/like', headers={'X-Requested-With': 'fetch', 'X-CSRFToken': token})
    check('guest like blocked', r.status_code == 302 and '/login' in r.headers['Location'])
    
    r = client.post('/stories/new', data={'image': (io.BytesIO(PNG_1PX), 'story.png')},
                    content_type='multipart/form-data')
    check('guest story blocked', r.status_code in (302, 400))
    
    r = client.post('/post/1/save', headers={'X-Requested-With': 'fetch', 'X-CSRFToken': token})
    check('guest bookmark blocked', r.status_code == 302 and '/login' in r.headers['Location'])
    
    # 11. deleting someone else's post forbidden
    r = client.get('/login')
    token4 = csrf_of(r.get_data(as_text=True))
    client.post('/login', data={'csrf_token': token4, 'username': 'ali_dev', 'password': '123456'})
    with app.app_context():
        from app.models import Post, User
        ali = User.query.filter_by(username='ali_dev').first()
        sara_post = Post.query.filter(Post.user_id != ali.id).first()
        post_id = sara_post.id
    r = client.post(f'/post/{post_id}/delete', headers={'X-CSRFToken': token4})
    check("delete others' post forbidden", r.status_code == 403)
    
    r = client.post(f'/story/{story_id}/delete', headers={'X-CSRFToken': token4})
    check("delete others' story forbidden", r.status_code == 403)
    
    # 13. ali sees the DM; unread count drops to zero after opening the thread
    with app.app_context():
        from app.models import Message
        unread_before = Message.query.filter_by(recipient_id=ali.id, is_read=False).count()
    r = client.get('/messages/sara')
    check('dm marks messages read', unread_before > 0)
    with app.app_context():
        from app.models import Message
        unread_after = Message.query.filter_by(recipient_id=ali.id, is_read=False).count()
    check('dm unread cleared', unread_after == 0)
    
    # 14. author can delete own story, then it is gone
    client.get('/logout')
    r = client.get('/login')
    token5 = csrf_of(r.get_data(as_text=True))
    client.post('/login', data={'csrf_token': token5, 'username': 'sara', 'password': '123456'})
    r = client.post(f'/story/{story_id}/delete', headers={'X-CSRFToken': token5})
    check('delete own story', r.status_code == 302)
    with app.app_context():
        from app import db as _db
        check('deleted story gone', _db.session.get(Story, story_id) is None)
    
    # 12. duplicate username rejected (logged in as ali_dev; must be guest)
    client.get('/logout')
    r = client.get('/register')
    token3 = csrf_of(r.get_data(as_text=True))
    r = client.post('/register', data={'csrf_token': token3, 'username': 'sara',
                                       'email': 'new@example.com', 'password': '123456',
                                       'confirm_password': '123456'})
    check('duplicate username rejected', 'already taken' in r.get_data(as_text=True))
    
    print('\n' + ('🎉 All tests passed' if ok else '⚠️ Some tests failed'))
    raise SystemExit(0 if ok else 1)
    


if __name__ == '__main__':
    main()
