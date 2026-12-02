import sys
import doctest
import unittest
sys.path.append('../')
from meaningless.utilities import common


class UnitTests(unittest.TestCase):

    def test_common_doctests(self):
        failure_count, _test_count = doctest.testmod(common, optionflags=doctest.ELLIPSIS)
        self.assertEqual(failure_count, 0, 'Doctests failed')


if __name__ == "__main__":
    unittest.main()
