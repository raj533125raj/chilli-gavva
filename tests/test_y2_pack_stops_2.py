"""Y2-B: days four and five of the week in tests/test_p1_pack_stops.py."""
import unittest

from tests import test_p1_pack_stops as week


class MoreDays(week.Week):
    def test_the_buffer_is_never_empty(self):
        self.play(range(3, 5))


if __name__ == '__main__':
    unittest.main()
