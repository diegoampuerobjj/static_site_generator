import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from markdown.main_image import first_image
from markdown.markdown_blocks import markdown_to_html_node


@dataclass(frozen=True)
class Post:
    slug: str
    title: str
    date: date
    description: str
    image_alt: str = ""
    image_src: str = ""


def extract_title(markdown):
    lines = markdown.split("\n")
    for line in lines:
        if line.startswith("# "):
            new_line = line[2:]
            return new_line.strip()
    raise Exception("markdown has no valid title heading")


def unquote(value):
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def split_frontmatter(markdown):
    """Return (metadata, body). Metadata is empty when the file has no header.

    The header is a run of `key: value` lines between two `---` fences at the
    top of the file. Values stay strings; callers interpret dates themselves.
    """
    lines = markdown.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, markdown

    try:
        end = lines.index("---", 1)
    except ValueError:
        raise ValueError("frontmatter has no closing '---'") from None

    metadata = {}
    for line in lines[1:end]:
        if line.strip() == "":
            continue
        if ":" not in line:
            raise ValueError(f"invalid frontmatter line: {line}")
        key, value = line.split(":", 1)
        key = key.strip()
        if key == "":
            raise ValueError(f"invalid frontmatter line: {line}")
        metadata[key] = unquote(value.strip())

    body = "\n".join(lines[end + 1 :])
    if body.startswith("\n"):
        body = body[1:]
    if markdown.endswith("\n"):
        body += "\n"
    return metadata, body


def parse_post_date(value, source):
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"{source} has an invalid date: {value}") from None
    if parsed.isoformat() != value:
        raise ValueError(f"{source} has an invalid date: {value}")
    return parsed


def collect_posts(blog_dir):
    blog_dir = Path(blog_dir)
    if not blog_dir.is_dir():
        return []

    posts = []
    for path in sorted(blog_dir.glob("*.md")):
        if path.name == "index.md":
            continue
        text = path.read_text(encoding="utf-8")
        metadata, body = split_frontmatter(text)
        title = metadata.get("title") or extract_title(body)
        if "date" not in metadata:
            raise ValueError(f"{path} is missing a date")
        image = first_image(body)
        image_alt, image_src = image if image else ("", "")
        posts.append(
            Post(
                slug=path.stem,
                title=title,
                date=parse_post_date(metadata["date"], path),
                description=metadata.get("description", ""),
                image_alt=image_alt,
                image_src=image_src,
            )
        )
    return posts


MONTHS = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)


def format_post_date(post_date):
    return f"{post_date.day} {MONTHS[post_date.month - 1]} {post_date.year}"


def escape_html(text):
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def render_post_card(post):
    """One index entry: image, then date, title, and description.

    The title keeps the body size. The date and description are marked so
    the stylesheet can draw them smaller.
    """
    parts = ['<div class="post">']
    if post.image_src:
        parts.append(
            f'<img src="{escape_html(post.image_src)}" alt="{escape_html(post.image_alt)}">'
        )
    parts.append(f'<p class="date">{format_post_date(post.date)}</p>')
    parts.append(
        f'<p><a href="/blog/{escape_html(post.slug)}">{escape_html(post.title)}</a></p>'
    )
    if post.description:
        parts.append(f'<p class="description">{escape_html(post.description)}</p>')
    parts.append("</div>")
    return "".join(parts)


def render_post_list(posts):
    """Cards in date order, newest first. Same day follows filename order."""
    ordered = sorted(posts, key=lambda post: post.slug)
    ordered = sorted(ordered, key=lambda post: post.date, reverse=True)
    if not ordered:
        return "<p>No posts yet.</p>"
    cards = "".join(render_post_card(post) for post in ordered)
    return f'<div class="posts">{cards}</div>'


def destination_for(content_root, docs_root, md_path):
    """Map a markdown file to the HTML file that should be written.

    A file directly in content/blog/ is a post: poem.md is written to
    blog/poem/index.html so the public URL stays /blog/poem/. index.md is
    left out of that rule so a blog section page can still exist. Every
    other file keeps its relative path, with .md swapped for .html.
    """
    rel = Path(os.path.relpath(md_path, content_root))
    if rel.parent == Path("blog") and rel.suffix == ".md" and rel.name != "index.md":
        return Path(docs_root) / "blog" / rel.stem / "index.html"
    return Path(docs_root) / rel.with_suffix(".html")


def generate_page(from_path, template_path, dest_path, basepath, posts=None):
    print(f"Generating page from {from_path} to {dest_path} using {template_path}")

    with open(from_path, "r", encoding="utf-8") as f:
        md_content = f.read()

    with open(template_path, "r", encoding="utf-8") as f:
        html_content = f.read()

    metadata, body = split_frontmatter(md_content)
    html_string = markdown_to_html_node(body).to_html()
    if posts is not None and "{{ BlogPosts }}" in html_string:
        listing = render_post_list(posts)
        html_string = html_string.replace("<p>{{ BlogPosts }}</p>", listing)
        html_string = html_string.replace("{{ BlogPosts }}", listing)
    title_page = metadata.get("title") or extract_title(body)

    new_content = html_content.replace("{{ Title }}", title_page)
    new_content = new_content.replace("{{ Content }}", html_string)
    new_content = new_content.replace('href="/', 'href="' + basepath)
    new_content = new_content.replace('src="/', 'src="' + basepath)

    dir_path = os.path.dirname(dest_path)
    os.makedirs(dir_path, exist_ok=True)

    with open(dest_path, "w", encoding="utf-8") as f:
        f.write(new_content)


def generate_page_recursively(dir_path_content, template_path, dest_dir_path, basepath):
    posts = collect_posts(os.path.join(dir_path_content, "blog"))
    _generate_tree(
        dir_path_content,
        dir_path_content,
        template_path,
        dest_dir_path,
        basepath,
        posts,
    )


def _generate_tree(current_dir, content_root, template_path, docs_root, basepath, posts):
    for content in os.listdir(current_dir):
        content_path = os.path.join(current_dir, content)
        if os.path.isfile(content_path):
            if os.path.splitext(content_path)[1] == ".md":
                dest_path = destination_for(content_root, docs_root, content_path)
                generate_page(content_path, template_path, dest_path, basepath, posts)
        elif os.path.isdir(content_path):
            _generate_tree(
                content_path,
                content_root,
                template_path,
                docs_root,
                basepath,
                posts,
            )
