from flask import (Blueprint, abort, jsonify, redirect, render_template, request,
                   url_for)
from flask_login import current_user, login_required

from app import db
from app.models import Message, User
from app.utils import time_ago

messages_bp = Blueprint('messages', __name__)


def conversations_for(user):
    messages = (Message.query
                .filter((Message.sender_id == user.id) | (Message.recipient_id == user.id))
                .order_by(Message.created_at.asc())
                .all())
    grouped = {}
    for message in messages:
        grouped.setdefault(message.other_user_id(user.id), []).append(message)

    conversations = []
    for other_id, thread in grouped.items():
        other = db.session.get(User, other_id)
        if other is None:
            continue
        last = thread[-1]
        conversations.append({
            'user': other,
            'last': last,
            'unread': sum(1 for m in thread if m.recipient_id == user.id and not m.is_read),
        })
    conversations.sort(key=lambda item: item['last'].created_at, reverse=True)
    return conversations


def unread_count_for(user):
    return Message.query.filter_by(recipient_id=user.id, is_read=False).count()


@messages_bp.route('/messages')
@login_required
def inbox():
    return render_template('messages/inbox.html', conversations=conversations_for(current_user))


@messages_bp.route('/messages/new')
@login_required
def new_conversation():
    query = request.args.get('q', '').strip()[:60]
    users_query = User.query.filter(User.id != current_user.id)
    if query:
        pattern = f'%{query}%'
        users_query = users_query.filter(
            User.username.ilike(pattern) | User.full_name.ilike(pattern)
        )
    users = users_query.order_by(User.username.asc()).limit(25).all()
    return render_template('messages/new.html', users=users, query=query)


@messages_bp.route('/messages/<username>')
@login_required
def thread(username):
    other = User.query.filter_by(username=username.lower()).first_or_404()
    if other == current_user:
        return redirect(url_for('messages.inbox'))

    messages = (Message.query
                .filter(((Message.sender_id == current_user.id) & (Message.recipient_id == other.id)) |
                        ((Message.sender_id == other.id) & (Message.recipient_id == current_user.id)))
                .order_by(Message.created_at.asc())
                .all())

    changed = False
    for message in messages:
        if message.recipient_id == current_user.id and not message.is_read:
            message.is_read = True
            changed = True
    if changed:
        db.session.commit()

    return render_template('messages/thread.html', other=other, messages=messages)


@messages_bp.route('/messages/<username>/send', methods=['POST'])
@login_required
def send(username):
    other = User.query.filter_by(username=username.lower()).first_or_404()
    if other == current_user:
        abort(400)

    body = request.form.get('body', '').strip()[:1000]
    if not body:
        return jsonify({'error': 'empty'}), 400

    message = Message(sender_id=current_user.id, recipient_id=other.id, body=body)
    db.session.add(message)
    db.session.commit()

    return jsonify({
        'id': message.id,
        'body': message.body,
        'mine': True,
        'time': time_ago(message.created_at),
    })


@messages_bp.route('/messages/<username>/poll')
@login_required
def poll(username):
    other = User.query.filter_by(username=username.lower()).first_or_404()
    if other == current_user:
        abort(400)
    after_id = max(request.args.get('after', 0, type=int) or 0, 0)

    new_messages = (Message.query
                    .filter(((Message.sender_id == current_user.id) & (Message.recipient_id == other.id)) |
                            ((Message.sender_id == other.id) & (Message.recipient_id == current_user.id)),
                            Message.id > after_id)
                    .order_by(Message.created_at.asc())
                    .limit(100)
                    .all())

    changed = False
    items = []
    for message in new_messages:
        if message.recipient_id == current_user.id and not message.is_read:
            message.is_read = True
            changed = True
        items.append({
            'id': message.id,
            'body': message.body,
            'mine': message.sender_id == current_user.id,
            'time': time_ago(message.created_at),
        })
    if changed:
        db.session.commit()

    return jsonify({'messages': items})
