import unittest,time
from unittest.mock import Mock
from types import SimpleNamespace
import test_banter1718
import test_dynamic_banter1724
from dynamic_banter import Cue,Request
from missions import Contract
from speech_text import speech_text

class CelebrationGenerator(unittest.TestCase):
    def test_dynamic_positive_prompt_and_history(self):
        fixture=test_dynamic_banter1724.GeneratorTests();fixture.setUp()
        try:
            fixture.plan.ask.return_value='Magnificent work! I believe we may actually deserve a drink after that performance.'
            line=fixture.engine.generate(fixture.plan,'auto',Cue('mission',{'mission_title':'Cargo delivery','visible_objectives_completed':2,'visible_objectives_total':2}),'Maximum sarcasm')
            self.assertIsNotNone(line)
            prompt=fixture.plan.ask.call_args.args[0]['instructions']
            self.assertIn('Cargo delivery',prompt)
            self.assertIn('genuinely enthusiastic',prompt)
            self.assertIn('do not roast',prompt)
            self.assertIn('do not repeat the already spoken completion notice',prompt)
            self.assertIsNone(fixture.engine.generate(fixture.plan,'auto',Cue('mission'),'Maximum sarcasm'))
        finally:fixture.doCleanups()
    def test_nyx_in_full_sentences(self):
        for raw,expected in [
            ('Destination NYX I.','Destination Nix one.'),
            ('You are approaching Nyx 1.','You are approaching Nix one.'),
            ('Nyx I was surveyed.','Nix one was surveyed.'),
            ('In Nyx I was docked.','In Nix I was docked.'),
            ('We are heading to Nyx II.','We are heading to Nix two.'),
            ('NIX I is our next destination.','Nix one is our next destination.')]:
            with self.subTest(raw=raw):self.assertEqual(speech_text(raw),expected)

class CelebrationDelivery(unittest.TestCase):
    def setUp(self):
        f=test_banter1718.AppRoastTests();f.setUp();self.a=f.a
        a=self.a
        a.plan=Mock();a.plan.status.return_value='Using ChatGPT plan — test'
        a.dynamic_banter=Mock();a.dynamic_banter.peek.return_value=None
        a.flight_log=SimpleNamespace(loc='Nyx');a.telemetry=SimpleNamespace(connection_generation=1)
        a.cfg['roast_banter']=False
        a.pending_mission_banter=None
        self.frame={'game':{'state':'GAME_STATE_IN_GAME'}}
        self.contract=Contract(('id','contract'),'Cargo delivery','','',(2,2))
    def test_mission_works_with_roasts_disabled(self):
        a=self.a;a.dynamic_banter.offer.return_value=True
        a.queue_mission_celebration(self.frame,self.contract)
        req=a.dynamic_banter.offer.call_args.args[0]
        self.assertEqual(req.cue.kind,'mission')
        self.assertEqual(req.cue.facts['mission_title'],'Cargo delivery')
        self.assertTrue(a.banter_valid(req,time.monotonic(),self.frame))
        a.cfg['mission_commentary']=False
        self.assertFalse(a.banter_valid(req,time.monotonic(),self.frame))
    def test_pending_mission_has_priority_over_idle(self):
        a=self.a;a.dynamic_banter.offer.return_value=False
        a.queue_mission_celebration(self.frame,self.contract)
        self.assertEqual(a.pending_mission_banter.cue.kind,'mission')
        a.dynamic_banter.peek.return_value=(Request(Cue('idle'),1,time.monotonic()+20),'old roast')
        a.dynamic_banter.offer.return_value=True
        a.poll_banter(self.frame)
        self.assertTrue(a.jobs.empty())
        self.assertIsNone(a.pending_mission_banter)
        self.assertEqual(a.dynamic_banter.offer.call_args.args[0].cue.kind,'mission')
    def test_professional_or_disconnected_skip_dynamic(self):
        a=self.a;a.mode='Professional'
        a.queue_mission_celebration(self.frame,self.contract)
        a.dynamic_banter.offer.assert_not_called()
        a.mode='Maximum sarcasm';a.plan.status.return_value='ChatGPT plan not connected'
        a.queue_mission_celebration(self.frame,self.contract)
        a.dynamic_banter.offer.assert_not_called()
    def test_mission_waits_for_alert(self):
        a=self.a;r=Request(Cue('mission'),1,time.monotonic()+30)
        a.dynamic_banter.peek.return_value=(r,'Excellent fresh celebration')
        a.alert_active.set();a.poll_banter(self.frame);self.assertTrue(a.jobs.empty())
        a.alert_active.clear();a.poll_banter(self.frame)
        self.assertEqual(a.jobs.get_nowait(),('dynamic_banter',(r,'Excellent fresh celebration')))
