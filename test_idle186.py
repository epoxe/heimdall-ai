"""Exercise the actual app refresh path with the cinematic avatar and a fake mic."""
import random
import threading
import unittest
from unittest.mock import Mock, patch
from app import App
from avatar import PixelAvatar, duration

class IdleAppTests(unittest.TestCase):
    def setUp(self):
        a=App.__new__(App)
        a.phase=0.;a.wave=Mock();a.wave.winfo_width.return_value=100;a.wave.winfo_height.return_value=48
        a.alert_active=threading.Event();a.busy=threading.Event();a.muted=threading.Event()
        a.chirping=False;a.speaking=False;a.voice_fault=False
        a.recording=True;a.ptt_active=False;a.wake_pending=False
        a.levels=[0.]*48;a.audio_at=0.;a.wave_label=Mock()
        a.crt_enabled=False;a.reboot_until=0.;a.sim_enabled=False;a.crt_screens=Mock()
        a.avatar_pcm=(0.,0.);a.alert_pcm=(0.,0.);a.alert_rank=2;a.alert_fallback=False
        a.avatar_neural=True;a.avatar_state=Mock();a.root=Mock()
        a.avatar=PixelAvatar(Mock(),photo_factory=Mock(),rng=random.Random(17))
        self.a=a
    def draw(self,t):
        with patch('app.time.monotonic',return_value=t):
            self.a.draw_wave()
    def test_passive_monitoring_actually_reaches_coffee(self):
        self.draw(0)
        self.assertEqual(self.a.avatar.state,'idle')
        self.assertTrue(self.a.can_preview_avatar())
        self.assertTrue(self.a.recording)
        self.draw(70)
        self.assertEqual(self.a.avatar.current_gesture,'coffee')
        self.draw(71.8)
        self.assertEqual(self.a.avatar.current_sprite,'coffee_sip')
        self.a.avatar_state.set.assert_called_with('AVATAR  /  COFFEE BREAK')
        self.draw(70+duration('coffee')+.1)
        self.assertIsNone(self.a.avatar.current_gesture)
    def test_active_ptt_and_wake_command_preempt_coffee(self):
        for flag in ('ptt_active','wake_pending'):
            with self.subTest(flag=flag):
                self.draw(0)
                self.a.avatar.preview_gesture('coffee');self.draw(1)
                self.assertEqual(self.a.avatar.current_gesture,'coffee')
                setattr(self.a,flag,True)
                self.draw(2)
                self.assertEqual(self.a.avatar.state,'listening')
                self.assertIsNone(self.a.avatar.current_gesture)
                self.assertFalse(self.a.can_preview_avatar())
                setattr(self.a,flag,False)
                self.draw(3)
                self.assertEqual(self.a.avatar.state,'idle')
    def test_preview_during_passive_wake_listening(self):
        self.draw(1);self.a.avatar.preview_gesture('coffee');self.draw(2)
        self.assertEqual(self.a.avatar.current_gesture,'coffee')
        self.a.busy.set();self.draw(3)
        self.assertEqual(self.a.avatar.state,'busy')
        self.assertFalse(self.a.can_preview_avatar())
    def test_speech_and_alert_still_take_priority(self):
        self.draw(1);self.a.avatar.preview_gesture('coffee');self.draw(2)
        self.a.speaking=True;self.draw(3)
        self.assertEqual(self.a.avatar.state,'speech')
        self.assertIsNone(self.a.avatar.current_gesture)
        self.a.alert_active.set();self.draw(4)
        self.assertEqual(self.a.avatar.state,'alert')
        self.assertFalse(self.a.can_preview_avatar())
    def test_laugh_effect_routes_to_cinematic_animation(self):
        self.draw(0)
        self.a.chirp_kind='laugh';self.a.chirping=True;self.draw(1)
        self.draw(1.3)
        self.assertEqual(self.a.avatar.state,'laugh')
        self.assertTrue(self.a.avatar.current_sprite.startswith('x_'))
        self.a.avatar_state.set.assert_called_with('AVATAR  /  LAUGHING')
        self.a.chirp_kind=None;self.a.chirping=False;self.draw(4)
        self.assertEqual(self.a.avatar.state,'idle')
