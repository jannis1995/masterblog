import json
from pathlib import Path
from threading import Lock

from flask import Flask, abort, redirect, render_template, request, url_for

app = Flask(__name__)
app.config['POSTS_FILE'] = Path(app.root_path) / 'posts.json'
write_lock = Lock()


def load_posts():
    """Read the current list on every request."""
    with app.config['POSTS_FILE'].open(encoding='utf-8') as file:
        return json.load(file)


def save_posts(posts):
    """Replace the old file only after writing the complete new list."""
    path = app.config['POSTS_FILE']
    temporary = path.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(posts, ensure_ascii=False, indent=4) + '\n',
                         encoding='utf-8')
    temporary.replace(path)


def fetch_post_by_id(posts, post_id):
    for post in posts:
        if post['id'] == post_id:
            return post
    abort(404, description='Post not found.')


def post_fields():
    return {key: request.form.get(key, '').strip()
            for key in ('author', 'title', 'content')}


@app.route('/')
def index():
    return render_template('index.html', posts=load_posts())


@app.get('/post/<int:post_id>')
def detail(post_id):
    post = fetch_post_by_id(load_posts(), post_id)
    return render_template('detail.html', post=post)


@app.route('/add', methods=['GET', 'POST'])
def add():
    if request.method == 'GET':
        return render_template('add.html', post={})

    fields = post_fields()
    if not all(fields.values()):
        return render_template('add.html', post=fields,
                               error='Please fill in all fields.'), 400

    with write_lock:
        posts = load_posts()
        next_id = max((post['id'] for post in posts), default=0) + 1
        posts.append(dict(fields, id=next_id, likes=0))
        save_posts(posts)
    return redirect(url_for('index'))


@app.route('/update/<int:post_id>', methods=['GET', 'POST'])
def update(post_id):
    if request.method == 'GET':
        post = fetch_post_by_id(load_posts(), post_id)
        return render_template('update.html', post=post)

    fields = post_fields()
    with write_lock:
        posts = load_posts()
        post = fetch_post_by_id(posts, post_id)
        if not all(fields.values()):
            return render_template('update.html', post=dict(fields, id=post_id),
                                   error='Please fill in all fields.'), 400
        post.update(fields)
        save_posts(posts)
    return redirect(url_for('index'))


@app.route('/delete/<int:post_id>', methods=['GET', 'POST'])
def delete(post_id):
    if request.method == 'GET':
        post = fetch_post_by_id(load_posts(), post_id)
        return render_template('delete.html', post=post)

    with write_lock:
        posts = load_posts()
        posts.remove(fetch_post_by_id(posts, post_id))
        save_posts(posts)
    return redirect(url_for('index'))


@app.post('/like/<int:post_id>')
def like(post_id):
    with write_lock:
        posts = load_posts()
        post = fetch_post_by_id(posts, post_id)
        post['likes'] = post.get('likes', 0) + 1
        save_posts(posts)
    return redirect(url_for('index'))


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
