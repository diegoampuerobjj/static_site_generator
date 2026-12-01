# static_site_generator

A small Python static site generator for [Kawsay](https://github.com/diegoampuerobjj/static_site_generator). Markdown under `content/` is rendered to HTML in `docs/`, and files in `static/` are copied alongside it. `docs/` is the site that gets published.

## How a page is produced

`src/main.py` does three things, in order:

1. Clears `docs/`.
2. Copies `static/` into `docs/`.
3. Walks `content/` and turns every `.md` file into an `.html` file at the same relative path.

`content/blog/poem/index.md` becomes `docs/blog/poem/index.html`, which a static host serves at `/blog/poem/`. The folder exists so the page can be named `index.html`. The page title is the first `# ` heading in the file. `template.html` is the shell: `{{ Title }}` and `{{ Content }}` are replaced, then root-relative `href` and `src` values are prefixed with the base path.

The homepage list of posts is written by hand in `content/index.md`. Nothing in the generator collects posts, dates, or tags.

## Layout

```
content/          markdown source; the directory tree is the URL tree
static/           CSS and images, copied into docs/ on each build
src/              generator and unittest suite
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
