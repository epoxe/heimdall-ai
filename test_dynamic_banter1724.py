import json, pathlib, tempfile, threading, time, unittest, queue
from unittest.mock import Mock
from types import SimpleNamespace
from dynamic_banter import Cue, Request, DynamicBanter, context, similar
from flight_events import Flight
from test_flight_events import data
import test_banter1718

class GeneratorTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=pathlib.Path(self.temp.name)/'banter.json'
        self.engine=DynamicBanter(self.path)
        self.plan=Mock()
        self.plan.status.return_value='Using ChatGPT plan — test'
        self.plan.ask.return_value='Our inertial dampeners deserve a medal for enduring your questionable flying technique.'
    def test_live_chatgpt_request_and_context(self):
        cue=Cue('pull',{'ship':'Polaris','measured_peak_g':9.4,'location':'Nyx'})
        line=self.engine.generate(self.plan,'auto',cue,'Maximum sarcasm')
        self.assertIsNotNone(line)
        payload,model=self.plan.ask.call_args.args
        self.assertEqual(model,'creative')
        self.assertIn('9.4',payload['instructions']);self.assertIn('Polaris',payload['instructions'])
        self.assertIn('acceleration magnitude',payload['instructions'])
        self.assertIn('never invent',payload['instructions'])
        self.assertEqual(json.loads(self.path.read_text()),[line])
    def test_skip_and_unsupported_details_never_reach_speech(self):
        for cue, line in (
            (Cue('radio',{'title':'Free Fall','artist':'Example'}),'SKIP'),
            (Cue('radio',{'title':'Free Fall','artist':'Example'}),'I can hear the guitar solo even from here.'),
            (Cue('stress',{'pilot_heart_rate':148}),'A pulse of 179 beats per minute seems rather lively.'),
            (Cue('stress',{'pilot_heart_rate':148}),'Your spacesuit could use a treadmill after that, Captain.'),
            (Cue('pull',{'measured_peak_g':8.2}),'Twelve for style and 14 G on the instruments.'),
        ):
            self.plan.ask.return_value=line
            with self.subTest(cue=cue.kind,line=line):
                self.assertIsNone(self.engine.generate(self.plan,'auto',cue,'Maximum sarcasm'))
        self.assertFalse(self.engine.history)
    def test_creative_selection_and_manual_override(self):
        from plan import select_model
        models=[{'slug':'instant','title':'Instant'},{'slug':'think','title':'Thinking'}]
        self.assertEqual(select_model(models,'creative'),'think')
        self.assertEqual(select_model(models[:1],'creative'),'instant')
        self.plan.ask.return_value='Eight gees. I see the chair has filed its own report.'
        self.assertTrue(self.engine.generate(self.plan,'configured-slug',Cue('pull',{'measured_peak_g':8}),'Dry wit'))
        self.assertEqual(self.plan.ask.call_args.args[1],'configured-slug')
    def test_repeats_rejected_across_restart_and_recent_prompt(self):
        cue=Cue('idle')
        first=self.engine.generate(self.plan,'auto',cue,'Maximum sarcasm')
        restarted=DynamicBanter(self.path)
        self.assertIsNone(restarted.generate(self.plan,'auto',cue,'Maximum sarcasm'))
        self.assertIn(first,self.plan.ask.call_args.args[0]['instructions'])
        self.plan.ask.return_value='I have seen automated cargo lifts demonstrate greater enthusiasm for interstellar exploration.'
        self.assertIsNotNone(restarted.generate(self.plan,'auto',cue,'Maximum sarcasm'))
    def test_similar_punchline(self):
        self.assertTrue(similar('Your dampeners deserve a medal for surviving your questionable flying technique.',
                                'Your dampeners deserve a medal for enduring your questionable flying technique.'))
    def test_disconnected_never_uses_canned_fallback(self):
        self.plan.status.return_value='ChatGPT plan not connected'
        self.assertIsNone(self.engine.generate(self.plan,'auto',Cue('idle'),'Maximum sarcasm'))
        self.plan.ask.assert_not_called()
        self.assertFalse(self.engine.offer(Request(Cue('idle'),1,time.monotonic()+20),self.plan,'auto','Maximum sarcasm'))
    def test_network_failure_async_and_single_inflight(self):
        started=threading.Event();release=threading.Event()
        def ask(*a):
            started.set();release.wait(2);raise RuntimeError('offline')
        self.plan.ask.side_effect=ask
        req=Request(Cue('idle'),1,time.monotonic()+20,1)
        self.assertTrue(self.engine.offer(req,self.plan,'auto','Maximum sarcasm'))
        self.assertTrue(started.wait(1))
        self.assertFalse(self.engine.offer(req,self.plan,'auto','Maximum sarcasm'))
        self.assertIsNone(self.engine.peek())
        release.set()
        end=time.monotonic()+1
        while self.engine.peek() is None and time.monotonic()<end:time.sleep(.01)
        self.assertEqual(self.engine.take(),(req,None))
        self.assertIsNone(self.engine.active)
    def test_only_whitelisted_context(self):
        frame=data(8.7);frame['actor']['state']={'player_name':'private player','uec_balance':1000}
        facts=context(frame,'Levski','Routine flight')
        self.assertEqual(facts['current_g'],8.7);self.assertEqual(facts['location'],'Levski')
        self.assertNotIn('private player',str(facts))
        self.assertNotIn('uec_balance',facts)
    def test_high_g_event_facts(self):
        f=Flight(threshold=lambda:6)
        f.update(data(7.2),now=0)
        kind,cue=f.update(data(-8.5),now=.5)
        self.assertEqual(kind,'pull');self.assertEqual(cue.kind,'pull')
        self.assertEqual(cue.facts['measured_peak_g'],8.5)
        self.assertTrue(cue.facts['maneuver_active'])
        self.assertIsNone(f.update(data(9),now=1))
    def test_professional_no_model_event(self):
        f=Flight(threshold=lambda:6)
        f.update(data(8),now=0,professional=True)
        self.assertEqual(f.update(data(8),now=.5,professional=True),('pull','High acceleration. 8.0 gees.'))

class DeliveryTests(unittest.TestCase):
    def setUp(self):
        fixture=test_banter1718.AppRoastTests();fixture.setUp();self.a=fixture.a
        self.a.telemetry=SimpleNamespace(connection_generation=1)
        self.a.events=queue.Queue()
        self.frame={'game':{'state':'GAME_STATE_IN_GAME'},'vehicle':{'state':{'name':'Polaris'}}}
        self.a.dynamic_banter=Mock()
        self.a.dynamic_banter.peek.return_value=None
    def req(self,kind='pull',**facts):
        return Request(Cue(kind,facts),1,time.monotonic()+30)
    def test_priority_and_stale_results(self):
        a=self.a;r=self.req(ship='Polaris')
        self.assertTrue(a.banter_valid(r,time.monotonic(),self.frame))
        a.alert_active.set();self.assertFalse(a.banter_ready(r,time.monotonic()));a.alert_active.clear()
        self.assertTrue(a.banter_ready(r,time.monotonic()))
        self.assertFalse(a.banter_valid(r,time.monotonic()+31,self.frame))
        a.telemetry.connection_generation=2
        self.assertFalse(a.banter_valid(r,time.monotonic(),self.frame))
    def test_commentary_stays_quiet_after_confirmed_down(self):
        a=self.a;a.sdk_awareness.downed=True;a.autonomy.mode='Medical emergency'
        self.assertFalse(a.banter_ready(self.req('pull'),time.monotonic()))
        self.assertFalse(a.banter_ready(self.req('idle'),time.monotonic()))
    def test_poll_delivers_only_when_safe(self):
        a=self.a;r=self.req(ship='Polaris')
        a.dynamic_banter.peek.return_value=(r,'Fresh line')
        a.ptt_active=True;a.poll_banter(self.frame);self.assertTrue(a.jobs.empty())
        a.ptt_active=False;a.poll_banter(self.frame)
        self.assertEqual(a.jobs.get_nowait(),('dynamic_banter',(r,'Fresh line')))
        a.dynamic_banter.take.assert_called_once()
    def test_no_result_skips_and_no_repeat_retry(self):
        a=self.a;r=self.req(ship='Polaris')
        a.dynamic_banter.peek.return_value=(r,None)
        a.poll_banter(self.frame);self.assertTrue(a.jobs.empty())
        a.dynamic_banter.take.assert_called_once()
