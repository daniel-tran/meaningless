import sys
import doctest
import unittest
sys.path.append('../')
from meaningless.utilities import common


class UnitTests(unittest.TestCase):

    def test_common_doctests(self):
        failure_count, _test_count = doctest.testmod(common, optionflags=doctest.ELLIPSIS)
        self.assertEqual(failure_count, 0, 'Doctests failed')

    def test_other_language_catalogues_resolve(self):
        from meaningless.utilities.language_catalogues import BOOK_LISTS, OTHER_LANGUAGE_EDITIONS
        self.assertGreater(len(OTHER_LANGUAGE_EDITIONS), 100)
        for code, language, _slug, list_key in OTHER_LANGUAGE_EDITIONS:
            self.assertEqual(common.get_translation_language(code), language)
            self.assertIn('/versions/', common.get_translation_copyright(code))
            books = BOOK_LISTS[list_key]
            john = next((chapters for book_id, _name, chapters in books if book_id == 'john'), 0)
            self.assertEqual(common.get_chapter_count('John', code), john)
            if john:
                native = next(name for book_id, name, _chapters in books if book_id == 'john')
                self.assertEqual(common.get_gateway_book_name('John', code), native)
                self.assertEqual(common.get_gateway_book_name(native, code), native)


if __name__ == "__main__":
    unittest.main()
