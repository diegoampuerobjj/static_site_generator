from markdown.inline_markdown import extract_markdown_images


def first_image(markdown):
    """Return the first image in a post, or None.

    A post's main image is the first `![alt](src)` in its body. Later images
    stay in the article and are not repeated on the blog index.
    """
    images = extract_markdown_images(markdown)
    if not images:
        return None
    alt, src = images[0]
    return alt, src
