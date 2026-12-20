import random, unittest
from unittest.mock import Mock
from avatar import GESTURES, IdleDirector, PixelAvatar, duration, manifest, animation_sprite, source_sprite, N

class PhotorealAnimationTests(unittest.TestCase):
    def setUp(self):
        self.a=PixelAvatar(Mock(),photo_factory=Mock(),rng=random.Random(17))
        self.a.render(now=0)
    def test_manifest_all_frames_exist(self):
        m=manifest();self.assertGreaterEqual(len(m['sprites']),50)
        for name,clip in m['animations'].items():
            self.assertGreater(duration(name),0)
            for f in clip['frames']:
                self.assertIn(f['sprite'],m['sprites']); self.assertGreater(f['ms'],0)
                self.assertEqual(source_sprite(f['sprite']).size,(416,416))
    def test_animation_sequences(self):
        m=manifest()
        for k in GESTURES:
            self.assertIn(k,m['animations']);self.assertFalse(m['animations'][k]['loop'])
            self.assertEqual(animation_sprite(k,duration(k)+.1),'idle')
        coffee=[f['sprite'] for f in m['animations']['coffee']['frames']]
        self.assertEqual([coffee.index(k) for k in ('coffee_low','coffee_raise','coffee_sip','coffee_satisfied')],sorted(coffee.index(k) for k in ('coffee_low','coffee_raise','coffee_sip','coffee_satisfied')))
        self.assertIn('disappoint',[f['sprite'] for f in m['animations']['disappointed']['frames']])
    def test_remains_idle_then_randomizes(self):
        d=IdleDirector(random.Random(8));d.reset(0)
        self.assertEqual(d.sample(1),'idle')
        got=set()
        for i in range(2400):
            d.sample(i*.25)
            if d.active:got.add(d.active)
        self.assertIn('coffee',got);self.assertIn('disappointed',got)
        self.assertGreaterEqual(len(got),6)
    def test_coffee_preempted_by_speech_and_alert(self):
        self.a.preview_gesture('coffee');self.a.render(now=1)
        self.a.render(now=2);self.assertEqual(self.a.current_gesture,'coffee')
        self.a.render(now=2.1,speaking=True,level=.8)
        self.assertEqual(self.a.current_sprite,'speak_high');self.assertIsNone(self.a.current_gesture)
        self.a.render(now=2.2,alert=True,speaking=True);self.assertEqual(self.a.current_sprite,'alert')
        self.a.render(now=3.2);self.assertEqual(self.a.current_sprite,'idle')
    def test_force_each_preview_and_return(self):
        t=1.
        for name in GESTURES:
            self.a.preview_gesture(name); self.a.render(now=t);self.assertEqual(self.a.current_gesture,name)
            self.a.render(now=t+duration(name)+.05);self.assertIsNone(self.a.current_gesture)
            t+=duration(name)+.1
    def test_processing_and_listening_preempt(self):
        self.a.preview_gesture('facepalm');self.a.render(now=1)
        self.a.render(now=2,busy=True);self.assertEqual(self.a.state,'busy');self.assertIsNone(self.a.current_gesture)
        self.a.render(now=3,listening=True);self.assertEqual(self.a.state,'listening')
        self.a.render(now=4);self.assertEqual(self.a.state,'idle')
    def test_bounded_cache_one_canvas_item_native_size(self):
        for i in range(400): self.a.render(now=i*.2,glitching=i%2==0)
        self.assertLessEqual(len(self.a.photos),100)
        self.a.canvas.create_image.assert_called_once()
        self.a.set_size(460);self.a.render(now=90)
        self.assertEqual(self.a.photo_factory.call_args.args[0].size,(460,460))

if __name__=='__main__':unittest.main()
