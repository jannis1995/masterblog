import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from app import app


class BlogTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'posts.json'
        self.addCleanup(app.config.update, POSTS_FILE=app.config['POSTS_FILE'],
                        TESTING=app.testing)
        app.config.update(TESTING=True, POSTS_FILE=self.path)
        self.client = app.test_client()
        self.post = dict(id=5, author='Ava', title='Hello', content='A short story.')
        self.write([self.post])

    def write(self, posts):
        self.path.write_text(json.dumps(posts), encoding='utf-8')

    def read(self):
        return json.loads(self.path.read_text(encoding='utf-8'))

    def test_home_reads_current_file(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        for text in ['Hello', 'Written by Ava', 'A short story.']:
            self.assertIn(text, response.text)
        self.write([])
        self.assertIn('No posts yet.', self.client.get('/').text)

    def test_html_in_posts_is_escaped(self):
        self.write([dict(self.post, content='<b>Text</b>')])
        self.assertIn('&lt;b&gt;Text&lt;/b&gt;', self.client.get('/').text)
