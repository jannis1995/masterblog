# Masterblog

A small Flask blog for the MSIT backend course. Browse posts, open a title to
read a single entry, or use the forms to create, edit, delete and like posts.

## Run locally

Use Python 3.11 or newer. From the project folder, create a virtual environment
with `python -m venv .venv`. Activate it with `.venv\Scripts\Activate.ps1`
in PowerShell or `source .venv/bin/activate` in Bash.

```sh
python -m pip install -r requirements.txt
python app.py
```

Open [the blog](http://127.0.0.1:5000/). In Codio, run `python3 app.py` and
select **Open Flask Application**. Stop the server with Ctrl+C.

## How it works

The home page renders the current contents of `posts.json` in a Jinja loop.
Each post has a numeric ID, an author, a title, content and a like count.
The file starts with two example posts. Changes persist across server restarts.

| Path | Behavior |
| --- | --- |
| `/` | List all posts |
| `/post/<id>` | Read one post |
| `/add` | Show the form on GET and create a post on POST |
| `/update/<id>` | Show current values on GET and save changes on POST |
| `/delete/<id>` | Show confirmation on GET and remove on POST |
| `/like/<id>` | Increment the counter on POST |

Blank fields return 400 and retain the draft. Unknown IDs return 404.
Successful changes redirect to the list. Likes count clicks, including repeated
clicks by the same reader.

## Tests

Run `python -m unittest -v`. Each test uses a temporary JSON file so the
examples and any posts you add stay intact.

This is a single-process learning project. A lock serializes changes within
that process. There are no user accounts or permissions. Anyone who can reach
a running instance can edit its posts. Use it only in a trusted environment.
