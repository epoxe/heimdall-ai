import unittest, random
from unittest.mock import Mock
from avatar import PixelAvatar, IdleDirector, duration, clip_spec, extra_clips
from cinematic_avatar import P, frame

class ExpressionsTests(unittest.TestCase):
    def test_every_clip_frame_exists(self):
        for name,spec in extra_clips().items():
            self.assertGreater(len({f['sprite'] for f in spec['frames']}),8)
            self.assertEqual(spec['frames'][-1]['sprite'],'idle')
            for f in spec['frames']:
                self.assertGreater(f['ms'],0)
                if f['sprite']!='idle':self.assertTrue((P/('gesture_'+f['sprite']+'.webp')).is_file())
        self.assertAlmostEqual(duration('laugh'),2.633,places=3)
    def test_idle_randoms(self):
        d=IdleDirector(random.Random(42)); seen=set()
        for i in range(4800):
            d.sample(i*.25);seen.add(d.active)
        self.assertTrue({'smirk','yawn','coffee'}.issubset(seen))
        self.assertNotIn('laugh',seen)
    def test_actual_laugh_sound_state_and_alert_priority(self):
        a=PixelAvatar(Mock(),photo_factory=Mock())
        a.render(now=0,chirping=True,laughing=True)
        a.render(now=.3,chirping=True,laughing=True)
        self.assertEqual(a.state,'laugh')
        self.assertTrue(a.current_sprite.startswith('x_'))
        a.render(now=.4,alert=True,speaking=True,chirping=True,laughing=True)
        self.assertEqual(a.state,'alert')
    def test_fixed_portrait_edges(self):
        idle=frame('pose_X.webp',416,0)
        for name in ('smirk','yawn','laugh_open'):
            posed=frame('gesture_x_'+name+'.webp',416,0)
            self.assertNotEqual(idle.tobytes(),posed.tobytes())
            for crop in [(0,0,416,70),(0,315,416,416)]:
                self.assertEqual(idle.crop(crop).tobytes(),posed.crop(crop).tobytes())
