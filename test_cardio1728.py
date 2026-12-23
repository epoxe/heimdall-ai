"""Regression tests for pulse-triggered GPT banter and its persistent cooldown."""
import pathlib
import tempfile
import time
import unittest
from unittest.mock import patch
from dynamic_banter import Cue, Request
from engagement import Engagement, STRESS_COOLDOWN
from test_engagement import frame
import test_dynamic_banter1724 as banter_tests

class CardioTests(unittest.TestCase):
    def test_sustained_high_pulse_routes_actual_bpm_to_gpt(self):
        e=Engagement()
        self.assertIsNone(e.update(frame(129),{},now=0))
        self.assertIsNone(e.update(frame(135),{},now=1))
        self.assertIsNone(e.update(frame(142),{},now=8))
        self.assertEqual(e.update(frame(147),{},now=9),('stress',Cue('stress',{'pilot_heart_rate':147})))
        self.assertIsNone(e.update(frame(150),{},now=2000))
    def test_cooldown_even_with_new_episode_and_reconnect(self):
        e=Engagement()
        e.update(frame(140),{},now=0,connection=1)
        self.assertIsNotNone(e.update(frame(140),{},now=8,connection=1))
        e.update(frame(),{},now=10,connection=1)
        e.update(frame(145),{},now=100,connection=2)
        self.assertIsNone(e.update(frame(145),{},now=108,connection=2))
        self.assertIsNone(e.update(frame(145),{},now=1807,connection=2))
        self.assertIsNotNone(e.update(frame(145),{},now=1808,connection=2))
    def test_actual_playback_extends_cooldown(self):
        e=Engagement()
        self.assertTrue(e.reserve_stress(8))
        e.mark_stress_spoken(39)
        self.assertFalse(e.reserve_stress(1838))
        self.assertTrue(e.reserve_stress(1839))
    def test_restart_preserves_cooldown(self):
        with tempfile.TemporaryDirectory() as d:
            path=pathlib.Path(d)/'stress.json'
            with patch('engagement.time.time',return_value=10000):
                e=Engagement(stress_path=path)
                e.reserve_stress(100)
            with patch('engagement.time.time',return_value=10100),patch('engagement.time.monotonic',return_value=15):
                restored=Engagement(stress_path=path)
                self.assertFalse(restored.stress_ready(15+STRESS_COOLDOWN-101))
                self.assertTrue(restored.stress_ready(15+STRESS_COOLDOWN-100))
    def test_low_pulse_and_disabled_cancel_pending(self):
        for cfg,bpm in (({},90),({'engage_stress':False},140),({},None)):
            e=Engagement();e.update(frame(140),{},now=0)
            e.update(frame(140),{},ready=False,now=8)
            self.assertIsNone(e.update(frame(bpm),cfg,ready=True,now=9))
    def test_professional_is_factual(self):
        e=Engagement();e.update(frame(142),{},professional=True,now=0)
        self.assertEqual(e.update(frame(142),{},professional=True,now=8),
                         ('stress','Pilot heart rate elevated, 142 beats per minute.'))
    def test_roast_off_still_observes_pulse(self):
        e=Engagement();e.update(frame(142),{'roast_banter':False},now=0)
        self.assertEqual(e.update(frame(142),{'roast_banter':False},now=8),
                         ('stress',Cue('stress',{'pilot_heart_rate':142})))

class GPTCardioTests(unittest.TestCase):
    def test_live_gpt_prompt_contains_cardio_context(self):
        f=banter_tests.GeneratorTests();f.setUp()
        self.addCleanup(f.doCleanups)
        f.plan.ask.return_value="Quite a lively pulse. I will keep the watch from this end."
        cue=Cue('stress',{'pilot_heart_rate':154})
        self.assertEqual(f.engine.generate(f.plan,'auto',cue,'Maximum sarcasm'),f.plan.ask.return_value)
        prompt=f.plan.ask.call_args.args[0]['instructions']
        for term in ('cause is unknown','154','fictional pilot','Do not repeat'):
            self.assertIn(term,prompt)
        self.assertIsNone(f.engine.generate(f.plan,'auto',cue,'Maximum sarcasm'))
    def test_stale_or_disabled_pulse_replies_not_played(self):
        f=banter_tests.DeliveryTests();f.setUp()
        frame_={'game':{'state':'GAME_STATE_IN_GAME'},**frame(145)}
        req=Request(Cue('stress',{'pilot_heart_rate':145}),1,time.monotonic()+30)
        a=f.a
        self.assertTrue(a.banter_valid(req,time.monotonic(),frame_))
        self.assertFalse(a.banter_valid(req,time.monotonic(),{**frame_,'actor':frame(90)['actor']}))
        a.cfg['engage_stress']=False
        self.assertFalse(a.banter_valid(req,time.monotonic(),frame_))
    def test_pending_mission_supersedes_cardio(self):
        f=banter_tests.DeliveryTests();f.setUp()
        a=f.a;req=f.req('stress',pilot_heart_rate=145)
        a.pending_mission_banter=f.req('mission');a.offer_pending_mission=lambda snap:None
        a.dynamic_banter.peek.return_value=(req,'Fresh cardio line')
        a.poll_banter({'game':{'state':'GAME_STATE_IN_GAME'},**frame(145)})
        self.assertTrue(a.jobs.empty());a.dynamic_banter.take.assert_called_once()
