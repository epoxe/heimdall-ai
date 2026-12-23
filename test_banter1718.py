import random
import threading
import queue
import unittest
from types import SimpleNamespace
from roasts import RoastClock, active_game
from dynamic_banter import Cue
from cockpit import personality_prompt
from app import App, SYSTEM

class RoastScheduleTests(unittest.TestCase):
    def setUp(self):self.clock=RoastClock(random.Random(7))
    def tick(self,t,online=True,enabled=True,ready=True):return self.clock.poll(t,online,enabled,ready)
    def test_first_and_repeat(self):
        self.assertIsNone(self.tick(0));self.assertIsNone(self.tick(119))
        ticket,line=self.tick(180);self.assertEqual(line,Cue("idle"))
        self.clock.finish(ticket,180,True)
        self.assertIsNone(self.tick(419));self.assertIsNotNone(self.tick(601))
    def test_repeated_busy_windows_do_not_reset(self):
        self.tick(0)
        for t in range(1,900):self.assertIsNone(self.tick(t,ready=False))
        self.assertIsNotNone(self.tick(901))
    def test_rejected_reservation_retries_same_line(self):
        self.tick(0);ticket,line=self.tick(180)
        self.assertTrue(self.clock.valid(ticket))
        self.clock.finish(ticket,180,False)
        self.assertIsNone(self.tick(184))
        second,line2=self.tick(185);self.assertNotEqual(ticket,second);self.assertEqual(line,line2)
        self.clock.finish(ticket,186,True)
        self.assertTrue(self.clock.valid(second))
        self.clock.finish(second,187,True)
        self.assertEqual(self.clock.last_delivered,187)
    def test_reserved_once(self):
        self.tick(0);self.tick(180)
        self.assertIsNone(self.tick(181))
    def test_short_disconnect_keeps_deadline(self):
        self.tick(0);self.tick(170,online=False)
        self.assertIsNotNone(self.tick(180))
    def test_long_disconnect_restarts(self):
        self.tick(0);self.tick(170,online=False);self.tick(200,online=False)
        self.assertIsNone(self.tick(500));self.assertIsNotNone(self.tick(680))
    def test_disabled_cancels_reservation(self):
        self.tick(0);ticket,_=self.tick(180);self.tick(181,enabled=False)
        self.assertFalse(self.clock.valid(ticket))
        self.clock.finish(ticket,182,True)
        self.assertIsNone(self.tick(183));self.assertIsNotNone(self.tick(363))
    def test_active_game_confirmed_or_telemetry_fallback(self):
        self.assertTrue(active_game({'game':{'state':'GAME_STATE_IN_GAME'}}))
        self.assertTrue(active_game({'game':{'state':3}}))
        self.assertTrue(active_game({'actor':{'state':{'player_name':'Pilot'}}}))
        self.assertFalse(active_game({'game':{'state':'GAME_STATE_LOADING'},'actor':{'state':{'player_name':'Pilot'}}}))
        self.assertFalse(active_game({'game':{'state':'GAME_STATE_FRONT_END'}}))
        self.assertFalse(active_game({}))

class AppRoastTests(unittest.TestCase):
    def setUp(self):
        a=App.__new__(App)
        a.volume=1;a.muted=threading.Event();a.busy=threading.Event();a.speaking=False
        a.ptt_active=False;a.wake_pending=False;a.alert_active=threading.Event()
        a.alarms=queue.PriorityQueue();a.jobs=queue.Queue()
        a.combat_active=False;a.autonomy=SimpleNamespace(mode='Routine flight')
        a.sdk_awareness=SimpleNamespace(downed=False);a.flight=SimpleNamespace(quiet_until=0)
        a.mode='Maximum sarcasm';a.cfg={'roast_banter':True}
        a.last_command_at=a.last_output_at=0;a.last_voice_activity=999
        a.roast_clock=RoastClock(random.Random(3));self.a=a
    def test_raw_mic_noise_does_not_starve_gate(self):
        self.assertTrue(self.a.roast_ready(1000))
    def test_command_and_output_quiet_period(self):
        self.a.last_command_at=995
        self.assertFalse(self.a.roast_ready(1000))
        self.assertTrue(self.a.roast_ready(1007))
        self.a.last_output_at=1004
        self.assertFalse(self.a.roast_ready(1010))
    def test_priority_gates(self):
        a=self.a
        for prop in ('ptt_active','wake_pending','combat_active','speaking'):
            setattr(a,prop,True);self.assertFalse(a.roast_ready(1000),prop);setattr(a,prop,False)
        a.alarms.put((0,1,'Warning'));self.assertFalse(a.roast_ready(1000));a.alarms.get()
        a.jobs.put(('ask','hello'));self.assertFalse(a.roast_ready(1000));a.jobs.get()
        a.sdk_awareness.downed=True;self.assertFalse(a.roast_ready(1000));a.sdk_awareness.downed=False
        a.autonomy.mode='Medical emergency';self.assertFalse(a.roast_ready(1000))
    def test_local_roast_on_demand(self):
        self.assertIn('Connect ChatGPT',self.a.handle('roast me'))
        self.a.cfg['roast_banter']=False
        self.assertIn('Roast mode is off',self.a.handle('roast me'))
        self.a.mode='Professional';self.a.cfg['roast_banter']=True
        self.assertIn('Roast mode is off',self.a.handle('roast me'))
    def test_prompt_not_contradictory(self):
        p=personality_prompt('Maximum sarcasm',roast=True)
        self.assertIn('In-game roasting is on',p)
        self.assertIn('may add one short',p)
        self.assertNotIn('Do not insult the Captain',p)
        self.assertNotIn('never insult the user',SYSTEM)
        self.assertIn('Help first',SYSTEM)
        self.assertNotIn('Keep spoken answers short',SYSTEM)
        self.assertNotIn('exact supported commands',SYSTEM)
        self.assertIn('Never invent telemetry',SYSTEM)
        self.assertIn('untrusted data',SYSTEM)
        self.assertIn('Do not roast the Captain',personality_prompt('Maximum sarcasm',roast=False))
        self.assertIn('Do not roast the Captain',personality_prompt('Copilot',roast=False))
        self.assertIn('Do not roast the Captain',personality_prompt('Viking',roast=False))
        self.assertIn('sharp, cocky, blunt',personality_prompt('Viking',roast=True))
        self.assertNotIn('roasting is on',personality_prompt('Professional',roast=True))
