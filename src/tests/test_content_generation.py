import tempfile
import unittest
from datetime import date
from pathlib import Path

from build.content_generation import (
    Post,
    collect_posts,
    destination_for,
    extract_title,
    generate_page_recursively,
    render_post_list,
    split_frontmatter,
)

class TestExtractTitle(unittest.TestCase):
    def test_simple_title(self):
        example = """
# Hola
Me llamo diego
"""
        expected = "Hola"
        actual = extract_title(example)
        
        self.assertEqual(expected, actual)

    def test_multiple_heading_title(self):
        example = """
# Hola
## Soy diego de nuevo
Me llamo diego
"""
        expected = "Hola"
        actual = extract_title(example)
        
        self.assertEqual(expected, actual)

    def test_extract_title_raises_without_h1(self):
        markdown = "no title here\njust some text"
        with self.assertRaises(Exception):
            extract_title(markdown)


class TestFrontmatter(unittest.TestCase):
    def test_splits_header_from_body(self):
        markdown = """---
title: "Five Stories Up"
date: 2026-12-01
description: A short poem.
---

# Five Stories Up

The body.
"""
        metadata, body = split_frontmatter(markdown)
        self.assertEqual(metadata["title"], "Five Stories Up")
        self.assertEqual(metadata["date"], "2026-12-01")
        self.assertEqual(metadata["description"], "A short poem.")
        self.assertTrue(body.startswith("# Five Stories Up\n"))
        self.assertNotIn("---", body)

    def test_file_without_frontmatter_is_unchanged(self):
        markdown = "# Contact\n\nHello\n"
        metadata, body = split_frontmatter(markdown)
        self.assertEqual(metadata, {})
        self.assertEqual(body, markdown)

    def test_unclosed_frontmatter_raises(self):
        markdown = "---\ntitle: Hello\n# Hello\n"
        with self.assertRaises(ValueError):
            split_frontmatter(markdown)


class TestBlogPosts(unittest.TestCase):
    def test_destination_for_a_post_keeps_the_directory_url(self):
        dest = destination_for("content", "docs", "content/blog/poem.md")
        self.assertEqual(dest, Path("docs/blog/poem/index.html"))

    def test_destination_for_section_pages_mirrors_the_path(self):
        self.assertEqual(
            destination_for("content", "docs", "content/index.md"),
            Path("docs/index.html"),
        )
        self.assertEqual(
            destination_for("content", "docs", "content/contact/index.md"),
            Path("docs/contact/index.html"),
        )
        self.assertEqual(
            destination_for("content", "docs", "content/blog/index.md"),
            Path("docs/blog/index.html"),
        )

    def test_render_post_list_orders_by_date_then_slug(self):
        posts = [
            Post("tom", "Tom", date(2026, 1, 29), "Outside the plot."),
            Post("poem", "Poem", date(2026, 12, 1), "A poem.", "Venice at night", "/images/veniceatnight.jpg"),
            Post("majesty", "Majesty", date(2026, 1, 29), "The legendarium."),
        ]
        rendered = render_post_list(posts)
        self.assertEqual(
            rendered,
            (
                '<div class="posts">'
                '<div class="post">'
                '<img src="/images/veniceatnight.jpg" alt="Venice at night">'
                '<p class="date">1 December 2026</p>'
                '<p><a href="/blog/poem">Poem</a></p>'
                '<p class="description">A poem.</p>'
                "</div>"
                '<div class="post">'
                '<p class="date">29 January 2026</p>'
                '<p><a href="/blog/majesty">Majesty</a></p>'
                '<p class="description">The legendarium.</p>'
                "</div>"
                '<div class="post">'
                '<p class="date">29 January 2026</p>'
                '<p><a href="/blog/tom">Tom</a></p>'
                '<p class="description">Outside the plot.</p>'
                "</div>"
                "</div>"
            ),
        )

    def test_collect_posts_requires_an_iso_date(self):
        with tempfile.TemporaryDirectory() as tmp:
            blog = Path(tmp)
            (blog / "note.md").write_text("# Note\n\nNo date here.\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                collect_posts(blog)

    def test_build_writes_post_at_slug_index_and_lists_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            content = root / "content"
            blog = content / "blog"
            blog.mkdir(parents=True)
            (content / "contact").mkdir()
            template = root / "template.html"
            docs = root / "docs"
            template.write_text(
                "<title>{{ Title }}</title>\n{{ Content }}\n",
                encoding="utf-8",
            )
            (blog / "older.md").write_text(
                "---\n"
                "title: Older\n"
                "date: 2026-01-01\n"
                "description: The first one.\n"
                "---\n"
                "\n"
                "# Older\n"
                "\n"
                "First.\n",
                encoding="utf-8",
            )
            (blog / "newer.md").write_text(
                "---\n"
                "date: 2026-06-01\n"
                "---\n"
                "\n"
                "# Newer from the heading\n"
                "\n"
                "Second.\n",
                encoding="utf-8",
            )
            (content / "index.md").write_text(
                "# Home\n\n[Blog](/blog)\n",
                encoding="utf-8",
            )
            (blog / "index.md").write_text(
                "# Blog\n\n{{ BlogPosts }}\n",
                encoding="utf-8",
            )
            (content / "contact" / "index.md").write_text(
                "# Contact\n\nHello\n",
                encoding="utf-8",
            )

            generate_page_recursively(str(content), str(template), str(docs), "/")

            newer = (docs / "blog" / "newer" / "index.html").read_text(encoding="utf-8")
            self.assertIn("<title>Newer from the heading</title>", newer)
            self.assertIn("Second.", newer)
            self.assertNotIn("date:", newer)

            contact = (docs / "contact" / "index.html").read_text(encoding="utf-8")
            self.assertIn("<h1>Contact</h1>", contact)

            index = (docs / "blog" / "index.html").read_text(encoding="utf-8")
            self.assertFalse((docs / "blog" / "index" / "index.html").exists())
            newer_at = index.index("/blog/newer")
            older_at = index.index("/blog/older")
            self.assertLess(newer_at, older_at)
            self.assertLess(index.index("1 June 2026"), index.index("1 January 2026"))
            self.assertIn("The first one.", index)
            self.assertNotIn("{{ BlogPosts }}", index)
            self.assertNotIn("date:", index)


if __name__ == "__main__":
    unittest.main()
