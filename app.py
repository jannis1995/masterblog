from pathlib import Path
import json

from flask import Flask, render_template

app = Flask(__name__)
app.config['POSTS_FILE'] = Path(app.root_path) / 'posts.json'


def load_posts():
    """Read the current list on every request."""
    with app.config['POSTS_FILE'].open(encoding='utf-8') as file:
        return json.load(file)


@app.route('/')
def index():
    return render_template('index.html', posts=load_posts())


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
