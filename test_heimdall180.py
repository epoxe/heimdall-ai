import unittest
from unittest.mock import Mock
from pathlib import Path
from avatar import PixelAvatar,manifest,animation_sprite,loudness_sprite
from norseline_theme import gauge_color,CRITICAL,WARNING,READY,MUTED,ACCENT
from PIL import Image

class HeimdallAnimationTests(unittest.TestCase):
    def test_all_idle_frames_from_pack_timings(self):
        frames=manifest()['animations']['idle']['frames']
        elapsed=0
        for f in frames:
            self.assertEqual(animation_sprite('idle',(elapsed+f['ms']/2)/1000),f['sprite'])
            elapsed+=f['ms']
        self.assertEqual(animation_sprite('idle',elapsed/1000),'idle')
    def test_audio_thresholds(self):
        self.assertEqual([loudness_sprite(x) for x in (0,.079,.08,.299,.30,.599,.60,1)],
                         ['idle','idle','speak_low','speak_low','speak_medium','speak_medium','speak_high','speak_high'])
    def test_state_priority_fallback_and_return(self):
        a=PixelAvatar(Mock(),photo_factory=Mock())
        a.render(now=0);self.assertEqual(a.current_sprite,'idle')
        a.preview_gesture('blink');a.render(now=1);self.assertEqual(a.current_sprite,'blink_half')
        a.render(now=1.1);self.assertEqual(a.current_sprite,'blink_closed')
        a.render(now=4,speaking=True,level=.8);self.assertEqual(a.current_sprite,'speak_high')
        a.render(now=5,speaking=True,level=.8,alert=True);self.assertEqual(a.current_sprite,'alert')
        a.render(now=6,speaking=True,level=.4,alert=True);self.assertEqual(a.current_sprite,'speak_medium')
        a.render(now=7);self.assertEqual(a.current_sprite,'idle')
        a.render(now=8,speaking=True,fallback=True);self.assertEqual(a.current_sprite,'speak_low')
        a.render(now=8.22,speaking=True,fallback=True);self.assertEqual(a.current_sprite,'speak_high')
        a.render(now=9,chirping=True);self.assertEqual(a.current_sprite,'alert')
    def test_cached_images_and_compact_layout(self):
        factory=Mock();a=PixelAvatar(Mock(),photo_factory=factory)
        for now in (0,.01,.02,.03):a.render(now=now)
        self.assertEqual(factory.call_count,1)
        a.render(now=4,speaking=True,level=.1);a.render(now=5);self.assertEqual(factory.call_count,3)
        a.set_size(200);a.render(now=5.1)
        self.assertEqual(factory.call_args.args[0].size,(200,200))
        a.set_size(256);a.render(now=5.2)
        self.assertEqual(factory.call_args.args[0].size,(256,256))
    def test_visual_gauges_only_use_reported_values(self):
        self.assertEqual(gauge_color(0,'—'),MUTED)
        self.assertEqual(gauge_color(0,'25%'),CRITICAL)
        self.assertEqual(gauge_color(1,'35%'),WARNING)
        self.assertEqual(gauge_color(2,'100%'),READY)
        self.assertEqual(gauge_color(5,'15,000'),ACCENT)
    def test_application_icon_and_bundler(self):
        p=Path(__file__).parent
        with Image.open(p/'heimdall_assets/heimdall.ico') as im:self.assertIn((256,256),im.ico.sizes())
        script=(p/'Build_EXE.bat').read_text()
        self.assertIn('--add-data "heimdall_assets;heimdall_assets"',script)
        self.assertIn('heimdall_bust.npz',script)
        self.assertIn('--collect-all moderngl',script)
        self.assertIn('heimdall_sprite_atlas.png',script)
        self.assertIn('--icon "heimdall_assets\\heimdall.ico"',script)
