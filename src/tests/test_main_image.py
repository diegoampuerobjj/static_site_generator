import unittest

from markdown.main_image import first_image


class TestMainImage(unittest.TestCase):
    def test_first_image_is_the_main_one(self):
        markdown = """# Title

![Cover](/images/cover.jpg)

Some text.

![Later](/images/later.jpg)
"""
        self.assertEqual(first_image(markdown), ("Cover", "/images/cover.jpg"))

    def test_post_without_an_image(self):
        self.assertIsNone(first_image("# Title\n\nNo picture here.\n"))


if __name__ == "__main__":
    unittest.main()
