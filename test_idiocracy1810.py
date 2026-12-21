import random
import sys
import threading
import time
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from idiocracy import ComedyClock, BITS, FIRST_DELAY, REPEAT_DELAY
from core import DEFAULT
from app import App
import test_banter1718

class ComedyScheduleTests(unittest.TestCase):
    def test_long_first_and_repeat_intervals(self):
        c=ComedyClock(random.Random(7));self.assertIsNone(c.poll(0,True,True,True))
        self.assertTrue(FIRST_DELAY[0]<=c.due<=FIRST_DELAY[1])
        due=c.due
        self.assertIsNone(c.poll(due-.01,True,True,True))
        self.assertIn(c.poll(due,True,True,True),BITS)
        self.assertTrue(REPEAT_DELAY[0]<=c.due-due<=REPEAT_DELAY[1])
        self.assertIsNone(c.poll(due+30,True,True,True))

    def test_busy_defers_until_safe_without_reset(self):
        c=ComedyClock(random.Random(7));c.poll(0,True,True,True)
        due=c.due
        for i in range(10):self.assertIsNone(c.poll(due+i,True,True,False))
        self.assertEqual(c.due,due)
        self.assertIn(c.poll(due+10,True,True,True),BITS)

    def test_offline_pause_and_disable(self):
        c=ComedyClock(random.Random(7));c.poll(0,True,True,True)
        due=c.due
        self.assertIsNone(c.poll(60,False,True,True))
        self.assertIsNone(c.poll(6000,False,True,True))
        self.assertIsNone(c.poll(6060,True,True,True))
        self.assertEqual(c.due,due+6000)
        self.assertIsNone(c.poll(7000,True,False,True));self.assertIsNone(c.due)
        self.assertIsNone(c.poll(7001,True,True,True))
        self.assertGreaterEqual(c.due,7001+FIRST_DELAY[0])

    def test_shuffle_no_repeats_until_exhausted(self):
        c=ComedyClock(random.Random(11));c.poll(0,True,True,True)
        lines=[c.poll(c.due,True,True,True) for _ in range(len(BITS)*3)]
        for start in range(0,len(lines),len(BITS)):
            self.assertEqual(set(lines[start:start+len(BITS)]),set(BITS))
        self.assertTrue(all(a!=b for a,b in zip(lines,lines[1:])))

class ComedyAppTests(unittest.TestCase):
    def setUp(self):
        fixture=test_banter1718.AppRoastTests();fixture.setUp()
        self.a=fixture.a;a=self.a
        a.dynamic_banter=SimpleNamespace(active=None);a.pending_mission_banter=None
        a.comedy_clock=ComedyClock(random.Random(5))
        self.frame={'game':{'state':'GAME_STATE_IN_GAME'}}
        a.telemetry=SimpleNamespace(snapshot=lambda:self.frame)
        a.cfg.update(voice_engine='kokoro',voice_index=0,rate=175)
        a.stop=threading.Event();a.interrupt=threading.Event();a.events=__import__('queue').Queue()
        a.history=[];a.avatar_audio=Mock();a.avatar_visemes=Mock();a.avatar_fault=Mock()
        a.ready_status=Mock(return_value='Ready');a.command_chirp=Mock()
        a.last_command_at=a.last_output_at=-1e9

    def test_default_and_gate(self):
        a=self.a
        self.assertTrue(DEFAULT['idiocracy_comedy'])
        self.assertTrue(a.comedy_ready(100,self.frame))
        for flag in ('ptt_active','wake_pending','combat_active','speaking','chirping'):
            setattr(a,flag,True);self.assertFalse(a.comedy_ready(100,self.frame));setattr(a,flag,False)
        a.busy.set();self.assertFalse(a.comedy_ready(100,self.frame))
        self.assertTrue(a.comedy_ready(100,self.frame,own_job=True));a.busy.clear()
        a.alert_active.set();self.assertFalse(a.comedy_ready(100,self.frame));a.alert_active.clear()
        a.alarms.put((0,0,'Warning'));self.assertFalse(a.comedy_ready(100,self.frame));a.alarms.get()
        a.muted.set();self.assertFalse(a.comedy_ready(100,self.frame));a.muted.clear()
        a.sdk_awareness.downed=True;self.assertFalse(a.comedy_ready(100,self.frame));a.sdk_awareness.downed=False
        a.dynamic_banter.active=object();self.assertFalse(a.comedy_ready(100,self.frame));a.dynamic_banter.active=None
        a.pending_mission_banter=object();self.assertFalse(a.comedy_ready(100,self.frame));a.pending_mission_banter=None
        a.last_output_at=95;self.assertFalse(a.comedy_ready(100,self.frame));a.last_output_at=0
        self.assertFalse(a.comedy_ready(100,{}))
        a.mode='Professional';self.assertFalse(a.comedy_ready(100,self.frame))
        a.mode='Maximum sarcasm';a.cfg['idiocracy_comedy']=False;self.assertFalse(a.comedy_ready(100,self.frame))

    def test_queue_once_and_drop_unsafe_time(self):
        a=self.a;a.poll_comedy(self.frame,0)
        due=a.comedy_clock.due
        a.poll_comedy(self.frame,due,safe=False);self.assertTrue(a.jobs.empty())
        a.poll_comedy(self.frame,due);job=a.jobs.get_nowait()
        self.assertEqual(job[0],'banter');self.assertEqual(job[1][:2],(due,'idiocracy'))
        self.assertIn(job[1][2],BITS)
        a.poll_comedy(self.frame,due+1);self.assertTrue(a.jobs.empty())

    def test_worker_uses_real_speech_path_and_laugh(self):
        a=self.a;voice=Mock();a.command_chirp.side_effect=lambda kind:a.stop.set()
        a.jobs.put(('banter',(time.monotonic(),'idiocracy',BITS[0])))
        engine=Mock();engine.getProperty.return_value=[SimpleNamespace(id='voice')]
        with patch('app.Plan',return_value=Mock()),patch('app.VoiceRouter',return_value=voice),patch.dict(sys.modules,{'pyttsx3':SimpleNamespace(init=lambda:engine)}):
            t=threading.Thread(target=a.worker,daemon=True);t.start();t.join(2)
            a.stop.set();t.join(1)
        voice.speak.assert_called_once()
        self.assertIn('Costco',voice.speak.call_args.args[0])
        a.command_chirp.assert_called_once_with('laugh')
        self.assertEqual(a.history,[])

    def test_worker_rechecks_after_voice_lane(self):
        a=self.a;voice=Mock()
        a.jobs.put(('banter',(time.monotonic(),'idiocracy',BITS[0])))
        engine=Mock();engine.getProperty.return_value=[SimpleNamespace(id='voice')]
        lane=Mock()
        def block(*args):
            a.combat_active=True;a.stop.set();return True
        lane.wait_normal.side_effect=block
        with patch('app.Plan',return_value=Mock()),patch('app.VoiceRouter',return_value=voice),patch('app.lane_for',return_value=lane),patch.dict(sys.modules,{'pyttsx3':SimpleNamespace(init=lambda:engine)}):
            a.worker()
        voice.speak.assert_not_called()
        a.command_chirp.assert_not_called()
        lane.release.assert_called_once_with(a,'normal')
