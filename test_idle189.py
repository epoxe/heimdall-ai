import random
import unittest
from unittest.mock import Mock
from avatar import IdleDirector, PixelAvatar, GESTURES, clip_spec, duration
from cinematic_avatar import P, frame

NEW = ('instrument_check', 'eye_roll', 'sigh', 'wink')

class Idle189Tests(unittest.TestCase):
    def test_all_frames_and_fixed_portrait(self):
        idle = frame('pose_X.webp', 416, 0)
        for name in NEW:
            with self.subTest(name=name):
                self.assertIn(name, GESTURES)
                spec = clip_spec(name)
                self.assertFalse(spec['loop'])
                self.assertEqual(spec['frames'][-1]['sprite'], 'idle')
                self.assertGreater(len({f['sprite'] for f in spec['frames']}), 8)
                for f in spec['frames']:
                    if f['sprite'] == 'idle':
                        continue
                    filename = 'gesture_' + f['sprite'] + '.webp'
                    self.assertTrue((P / filename).is_file())
                    posed = frame(filename, 416, 0)
                    for crop in [(0, 0, 416, 70), (0, 315, 416, 416)]:
                        self.assertEqual(idle.crop(crop).tobytes(), posed.crop(crop).tobytes())
                self.assertNotEqual(idle.tobytes(), frame('gesture_i189_'+name+'.webp',416,0).tobytes())

    def test_random_gestures_and_existing_coffee(self):
        d = IdleDirector(random.Random(42))
        seen = set()
        for i in range(28800):
            d.sample(i * .25)
            seen.add(d.active)
        self.assertTrue(set(NEW + ('coffee', 'yawn')).issubset(seen))
        self.assertNotIn('laugh', seen)

    def test_preview_and_priority(self):
        for name in NEW:
            with self.subTest(name=name):
                a = PixelAvatar(Mock(), photo_factory=Mock())
                a.render(now=0)
                a.preview_gesture(name)
                a.render(now=1)
                a.render(now=1.65)
                self.assertEqual(a.current_gesture, name)
                self.assertTrue(a.current_sprite.startswith('i189_'))
                a.render(now=1.7, alert=True)
                self.assertEqual(a.state, 'alert')
                self.assertIsNone(a.current_gesture)

if __name__ == '__main__':
    unittest.main()
