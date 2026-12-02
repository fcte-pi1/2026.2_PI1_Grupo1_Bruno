import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'firmware' / 'autonomo'))
from maze_policy import Policy


class PolicyTests(unittest.TestCase):
    def test_missing_front_never_moves(self):
        for bad in (None, float('nan'), float('inf'), -1):
            self.assertEqual(Policy().decide({'front': bad, 'left': 5, 'right': 50})[0], 'stop')

    def test_timeout_on_right_is_not_an_opening(self):
        p = Policy()
        for _ in range(5):
            self.assertEqual(p.decide({'front': 30, 'left': 5, 'right': None})[0], 'forward')

    def test_dead_end_turns_back_only_with_known_sides(self):
        self.assertEqual(Policy().decide({'front': 5, 'left': 4, 'right': 4})[0], 'uturn')
        self.assertEqual(Policy().decide({'front': 5, 'left': None, 'right': 4})[0], 'stop')

    def test_front_obstacle_prioritizes_clear_right(self):
        self.assertEqual(Policy().decide({'front': 5, 'left': 40, 'right': 40})[0], 'right')
        self.assertEqual(Policy().decide({'front': 5, 'left': 40, 'right': 4})[0], 'left')

    def test_opening_confirmation_and_cooldown(self):
        p = Policy()
        frame = {'front': 40, 'left': 5, 'right': 50}
        self.assertEqual(p.decide(frame)[0], 'forward')
        self.assertEqual(p.decide(frame)[0], 'right')
        for _ in range(4):
            self.assertEqual(p.decide(frame)[0], 'forward')

    def test_steering_away_from_close_wall(self):
        _, left, right = Policy().decide({'front': 30, 'left': 8, 'right': 2.5})
        self.assertLess(left, right)
        _, left, right = Policy().decide({'front': 30, 'left': 2.5, 'right': 8})
        self.assertGreater(left, right)

    def test_both_missing_sides_stop(self):
        self.assertEqual(Policy().decide({'front': 30, 'left': None, 'right': None})[0], 'stop')


if __name__ == '__main__':
    unittest.main()
