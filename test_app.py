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

    def test_add_from_form(self):
        self.assertIn('href="/add"', self.client.get('/').text)
        form = self.client.get('/add').text
        for key in ('author', 'title', 'content'):
            self.assertIn(f'name="{key}"', form)
        fields = dict(author='  Zoë ', title='Café', content='First line\nSecond line')
        response = self.client.post('/add', data=fields)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, '/')
        before, new = self.read()
        self.assertEqual(before, self.post)
        self.assertEqual(new['id'], 6)
        self.assertEqual(new['likes'], 0)
        self.assertEqual(new['author'], 'Zoë')
        self.assertIn('Café', self.client.get('/').text)

    def test_first_post(self):
        self.write([])
        self.client.post('/add', data=self.post)
        self.assertEqual(self.read()[0]['id'], 1)

    def test_invalid_add_preserves_input_and_file(self):
        response = self.client.post('/add', data={'title': 'Draft', 'author': '  '})
        self.assertEqual(response.status_code, 400)
        self.assertIn('Draft', response.text)
        self.assertEqual(self.read(), [self.post])

    def test_delete_requires_confirmation(self):
        other = dict(self.post, id=12, title='Keep this')
        self.write([self.post, other])
        self.assertIn('href="/delete/5"', self.client.get('/').text)
        self.assertIn('Hello', self.client.get('/delete/5').text)
        self.assertEqual(self.read(), [self.post, other])
        response = self.client.post('/delete/5')
        self.assertEqual(response.location, '/')
        self.assertEqual(self.read(), [other])
        self.assertEqual(self.client.post('/delete/5').status_code, 404)
        self.assertEqual(self.read(), [other])

    def test_delete_last_post(self):
        response = self.client.post('/delete/5', follow_redirects=True)
        self.assertIn('No posts yet.', response.text)
        self.assertEqual(self.read(), [])

    def test_update_form_and_save(self):
        self.assertIn('href="/update/5"', self.client.get('/').text)
        form = self.client.get('/update/5').text
        for expected in ['action="/update/5"', 'value="Ava"', 'value="Hello"',
                         '>A short story.</textarea>']:
            self.assertIn(expected, form)
        changes = dict(author='Mina', title='New title', content='Edited text')
        response = self.client.post('/update/5', data=dict(changes, id='2'))
        self.assertEqual(response.location, '/')
        self.assertEqual(self.read(), [dict(changes, id=5)])
        self.assertIn('Edited text', self.client.get('/').text)

    def test_invalid_update(self):
        response = self.client.post('/update/5', data={'title': 'Unfinished'})
        self.assertEqual(response.status_code, 400)
        self.assertIn('Unfinished', response.text)
        self.assertIn('action="/update/5"', response.text)
        self.assertEqual(self.read(), [self.post])

    def test_missing_post(self):
        for method in (self.client.get, self.client.post):
            for path in ('/update/9', '/delete/9'):
                self.assertEqual(method(path).status_code, 404)
        self.assertEqual(self.read(), [self.post])

    def test_like_survives_edit(self):
        self.assertIn('Like (0)', self.client.get('/').text)
        for count in (1, 2):
            response = self.client.post('/like/5', follow_redirects=True)
            self.assertIn(f'Like ({count})', response.text)
        self.client.post('/update/5', data=dict(self.post, title='Updated', likes=99))
        self.assertEqual(self.read()[0]['likes'], 2)

    def test_like_only_modifies_selected_post(self):
        self.write([self.post, dict(self.post, id=8, likes=3)])
        self.assertEqual(self.client.get('/like/8').status_code, 405)
        self.assertEqual(self.client.post('/like/99').status_code, 404)
        self.client.post('/like/8')
        self.assertEqual(self.read(), [self.post, dict(self.post, id=8, likes=4)])

    def test_detail_shows_one_post(self):
        self.write([self.post, dict(self.post, id=6, title='Another post')])
        self.assertIn('href="/post/5"', self.client.get('/').text)
        page = self.client.get('/post/5')
        self.assertIn('A short story.', page.text)
        self.assertNotIn('Another post', page.text)
        self.assertEqual(self.client.get('/post/99').status_code, 404)
