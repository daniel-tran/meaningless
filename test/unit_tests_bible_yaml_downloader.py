import unittest
import sys
sys.path.append('../')
from meaningless import YAMLDownloader, yaml_file_interface

# These tests just test for certain components which differ from the base downloader


class UnitTests(unittest.TestCase):

    # Note: Tests will only be run if they are prefixed with test_ in their method name.
    #       All other methods will simply be interpreted as test helper functions.

    def test_yaml_downloader_settings(self):
        bible = YAMLDownloader()
        self.assertEqual(bible.file_extension, '.yaml', 'Extension is incorrect')
        self.assertEqual(bible.file_writing_function.__module__, yaml_file_interface.write.__module__,
                         'Module of writing function is incorrect')
        self.assertEqual(bible.file_writing_function.__name__, yaml_file_interface.write.__name__,
                         'Name of writing function is incorrect')

    def test_yaml_downloader_editorial_flags(self):
        bible = YAMLDownloader(show_inline_notes=True, show_commentary_asides=True, show_inline_headings=True,
                               show_italics=True)
        self.assertTrue(bible.show_inline_notes, 'Inline notes flag was not stored')
        self.assertTrue(bible.show_commentary_asides, 'Commentary asides flag was not stored')
        self.assertTrue(bible.show_inline_headings, 'Inline headings flag was not stored')
        self.assertTrue(bible.show_italics, 'Italics flag was not stored')


if __name__ == "__main__":
    unittest.main()
