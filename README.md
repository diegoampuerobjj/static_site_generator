# static_site_generator

A small Python static site generator for [Kawsay](https://github.com/diegoampuerobjj/static_site_generator). Markdown under `content/` is rendered to HTML in `docs/`, and files in `static/` are copied alongside it. `docs/` is the site that gets published.

## How a page is produced

`src/main.py` does three things, in order:

1. Clears `docs/`.
2. Copies `static/` into `docs/`.
3. Walks `content/` and turns every `.md` file into HTML.

A post is one file directly in `content/blog/`:

```markdown
---
title: Five Stories Up
date: 2026-12-01
description: A short poem about coming home late.
---

# Five Stories Up
```

`content/blog/poem.md` is written to `docs/blog/poem/index.html`, so the public URL stays `/blog/poem/`. `date` is required and must be `YYYY-MM-DD`. `title` and `description` are optional; when `title` is absent, the page title is the first `# ` heading. The header is not part of the article. The parser only reads `key: value` lines, so it does not accept lists or nested values.

Every other markdown file keeps its relative path. `content/contact/index.md` is still a section page at `/contact/`.

`template.html` is the shell: `{{ Title }}` and `{{ Content }}` are replaced, then root-relative `href` and `src` values are prefixed with the base path. `content/blog/index.md` is the blog index, at `/blog/`. It contains `{{ BlogPosts }}`. That token is replaced, after the markdown is rendered, with a two-column grid of posts, newest first. Posts that share a date are ordered by filename. The first image in a post is its main image. On the index it sits above the date. The title stays at body size; the date and the description are 2px smaller, the description italic, the date faded. A narrow window uses one column. `content/blog/index.md` itself is not a post.

## Layout

```
content/          markdown source; blog posts are flat files in content/blog/
static/           CSS and images, copied into docs/ on each build
src/              html/, markdown/, and build/, plus main.py and tests/
template.html     HTML shell for every page
docs/             generated site
```

## Commands

From this directory, with Python 3:

```bash
./main.sh     # build with base path "/" and serve docs/ at http://localhost:8888
./build.sh    # build with base path "/static_site_generator/" for GitHub Pages
./test.sh     # python3 -m unittest discover -s src
```

`./build.sh` passes that base path because a GitHub project site is served from a subpath, not from the domain root. `./main.sh` leaves the base path as `/`, which is what the local server expects.
