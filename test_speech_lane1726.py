import queue,threading,time,unittest
from types import SimpleNamespace
from unittest.mock import Mock,patch
from speech_lane import SpeechLane,lane_for
from ship_alerts import enqueue,speak_alerts,ALERT_TTL
from app import App

class SpeechLaneTests(unittest.TestCase):
    def setUp(self):
        self.a=SimpleNamespace(stop=threading.Event(),interrupt=threading.Event(),alert_stop=threading.Event(),
            alert_active=threading.Event(),busy=threading.Event(),alarms=queue.PriorityQueue(),
            cfg={},volume=1.,events=queue.Queue(),alert_rank=2,alert_fallback=False,alert_audio=Mock())
        self.a.speech_lane=SpeechLane()
        self.lane=self.a.speech_lane
    def test_routine_and_shields_down_never_interrupt(self):
        a=self.a
        self.assertTrue(self.lane.try_normal(a))
        enqueue(a,'Taking hull damage.')
        enqueue(a,'Shields down.')
        self.assertFalse(a.interrupt.is_set())
        self.assertFalse(self.lane.try_alert(a,1))
        self.assertFalse(self.lane.try_alert(a,2))
        self.assertFalse(a.alert_active.is_set())
        self.lane.release(a,'normal')
        self.assertTrue(self.lane.try_alert(a,1))
        self.assertFalse(a.interrupt.is_set())
        self.lane.release(a,'alert')
    def test_critical_interrupts_but_never_overlaps(self):
        a=self.a
        self.assertTrue(self.lane.try_normal(a))
        enqueue(a,'Missile warning. Incoming threat detected.')
        self.assertTrue(a.interrupt.is_set())
        self.assertFalse(self.lane.try_alert(a,0))
        self.assertFalse(a.alert_active.is_set())
        self.lane.release(a,'normal')
        self.assertTrue(self.lane.try_alert(a,0))
        self.assertFalse(self.lane.try_normal(a))
        self.lane.release(a,'alert')
    def test_alerts_never_interrupt_equal_or_noncritical(self):
        a=self.a
        self.assertTrue(self.lane.try_alert(a,2))
        enqueue(a,'Shields down.')
        self.assertFalse(a.alert_stop.is_set())
        enqueue(a,'Pilot health critical.')
        self.assertTrue(a.alert_stop.is_set())
        self.lane.release(a,'alert')
        self.assertTrue(self.lane.try_alert(a,0))
        enqueue(a,'Hull critical.')
        self.assertFalse(a.alert_stop.is_set())
    def test_effect_and_voice_never_overlap(self):
        a=self.a
        self.assertTrue(self.lane.try_normal(a,effect=True))
        self.assertFalse(self.lane.try_normal(a))
        self.assertFalse(self.lane.try_alert(a,0))
        self.lane.release(a,'effect')
        self.assertTrue(self.lane.try_alert(a,0))
        self.assertFalse(self.lane.try_normal(a,effect=True))
    def test_noncritical_waits_during_ptt_but_no_deadlock(self):
        a=self.a;a.ptt_active=True
        self.assertFalse(self.lane.try_alert(a,2))
        a.busy.set()
        self.assertTrue(self.lane.try_alert(a,2))
    def test_warning_worker_waits_until_line_finishes(self):
        a=self.a
        self.assertTrue(self.lane.try_normal(a))
        enqueue(a,'Shields falling. 55 percent.')
        played=threading.Event()
        def play(*args):
            self.assertEqual(self.lane.owner,'alert')
            self.assertFalse(a.interrupt.is_set())
            played.set();a.stop.set()
        with patch('ship_alerts.play_warning',side_effect=play):
            t=threading.Thread(target=speak_alerts,args=(a,None),daemon=True);t.start()
            self.assertFalse(played.wait(.12))
            self.assertFalse(a.interrupt.is_set())
            self.lane.release(a,'normal')
            self.assertTrue(played.wait(1));t.join(1)
        self.assertFalse(a.alert_active.is_set())
    def test_critical_jumps_a_waiting_noncritical(self):
        a=self.a
        self.assertTrue(self.lane.try_normal(a))
        enqueue(a,'Taking hull damage.')
        played=[]
        def play(app,voice,line,rank):
            played.append((rank,line));a.stop.set()
        with patch('ship_alerts.play_warning',side_effect=play):
            t=threading.Thread(target=speak_alerts,args=(a,None),daemon=True);t.start()
            time.sleep(.08)
            enqueue(a,'Hull critical.')
            self.assertTrue(a.interrupt.is_set())
            self.assertFalse(a.alert_active.is_set())
            self.lane.release(a,'normal');t.join(1)
        self.assertEqual(played,[(0,'Hull critical.')])
    def test_expired_routine_alert_discarded(self):
        a=self.a
        a.alarms.put((2,time.monotonic()-ALERT_TTL[2]-1,'Old damage.'))
        enqueue(a,'Shields falling. 80 percent.')
        def play(app,voice,line,rank):
            a.stop.set()
            self.assertEqual(line,'Shields falling. 80 percent.')
        with patch('ship_alerts.play_warning',side_effect=play) as mock:
            speak_alerts(a,None)
            mock.assert_called_once()
    def test_typed_stop_is_immediate_not_a_queued_question(self):
        a=App.__new__(App);a.events=queue.Queue();a.jobs=queue.Queue()
        a.interrupt=threading.Event();a.alert_stop=threading.Event()
        self.assertFalse(a.queue_question('Stop speaking!'))
        self.assertTrue(a.interrupt.is_set());self.assertTrue(a.alert_stop.is_set())
        self.assertTrue(a.jobs.empty())
        self.assertTrue(a.queue_question('stop radio'))
        self.assertEqual(a.jobs.get_nowait(),('ask_logged','stop radio'))
