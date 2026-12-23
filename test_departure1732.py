import unittest,time
from dynamic_banter import Cue, Request, SEAT_EXIT_FALLBACK
from sdk_events import Awareness
import test_dynamic_banter1724 as fixtures

def event(name):return {'type':'GAME_EVENT_TYPE_ACTOR_'+name}
FRAME={'game':{'state':'GAME_STATE_IN_GAME'}}

class DepartureTests(unittest.TestCase):
    def test_leave_once_and_rearm(self):
        a=Awareness()
        self.assertEqual(a.update(FRAME,[event('LEAVE_SEAT')],1,now=1).kind,'seat_exit')
        self.assertIsNone(a.update(FRAME,[event('LEAVE_SEAT')],1,now=2))
        self.assertEqual(a.update(FRAME,[event('ENTER_SEAT')],1,now=3),'Welcome aboard, Captain!')
        self.assertEqual(a.update(FRAME,[event('LEAVE_SEAT')],1,now=4).kind,'seat_exit')
    def test_busy_generator_waits_and_expires(self):
        a=Awareness()
        self.assertIsNone(a.update(FRAME,[event('LEAVE_SEAT')],1,now=1,seat_exit_ready=False))
        self.assertEqual(a.update(FRAME,[],1,now=5).kind,'seat_exit')
        a=Awareness()
        a.update(FRAME,[event('LEAVE_SEAT')],1,now=1,seat_exit_ready=False)
        self.assertIsNone(a.update(FRAME,[],1,now=22))
    def test_reseat_cancels_pending_exit(self):
        a=Awareness()
        a.update(FRAME,[event('LEAVE_SEAT')],1,now=1,ready=False)
        self.assertEqual(a.update(FRAME,[event('ENTER_SEAT')],1,now=2),'Welcome aboard, Captain!')
        self.assertIsNone(a.update(FRAME,[],1,now=3))
    def test_death_cancels_pending_exit(self):
        a=Awareness();a.update(FRAME,[event('LEAVE_SEAT')],1,now=1,ready=False)
        self.assertEqual(a.update(FRAME,[event('DEAD')],1,now=2),'Pilot death detected.')
        self.assertIsNone(a.update(FRAME,[],1,now=3))
    def test_professional_and_roast_disabled(self):
        a=Awareness()
        self.assertEqual(a.update(FRAME,[event('LEAVE_SEAT')],1,now=1,professional=True),SEAT_EXIT_FALLBACK)
        a=Awareness()
        self.assertEqual(a.update(FRAME,[event('LEAVE_SEAT')],1,now=1,roast=False).kind,'seat_exit')
    def test_gpt_short_fresh_departure(self):
        f=fixtures.GeneratorTests();f.setUp();self.addCleanup(f.doCleanups)
        f.plan.ask.return_value='Shall we do something productive?'
        cue=Cue('seat_exit',{'seat_generation':1})
        self.assertEqual(f.engine.generate(f.plan,'auto',cue,'Maximum sarcasm'),f.plan.ask.return_value)
        payload,model=f.plan.ask.call_args.args
        self.assertIn('stood up',payload['instructions']);self.assertIn('reason is unknown',payload['instructions'])
        self.assertNotIn('"seat_generation"',payload['instructions'])
        self.assertIsNone(f.engine.generate(f.plan,'auto',cue,'Maximum sarcasm'))
    def test_delivery_and_reseat_expiry(self):
        f=fixtures.DeliveryTests();f.setUp();a=f.a
        a.sdk_awareness.seat_generation=2
        req=Request(Cue('seat_exit',{'seat_generation':2}),1,time.monotonic()+25)
        self.assertTrue(a.banter_valid(req,time.monotonic(),f.frame))
        a.dynamic_banter.peek.return_value=(req,'Time to earn our keep, apparently.')
        a.poll_banter(f.frame)
        self.assertEqual(a.jobs.get_nowait(),('dynamic_banter',(req,'Time to earn our keep, apparently.')))
        a.sdk_awareness.seat_generation=3
        self.assertFalse(a.banter_valid(req,time.monotonic(),f.frame))
    def test_fallback_on_generation_failure(self):
        f=fixtures.DeliveryTests();f.setUp();a=f.a
        a.sdk_awareness.seat_generation=1
        req=Request(Cue('seat_exit',{'seat_generation':1}),1,time.monotonic()+25)
        a.dynamic_banter.peek.return_value=(req,None)
        a.poll_banter(f.frame)
        k,payload=a.jobs.get_nowait()
        self.assertEqual((k,payload[2]),('banter',SEAT_EXIT_FALLBACK))
