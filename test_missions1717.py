import random, unittest, tempfile
from pathlib import Path
from missions import Missions
from flight_log import FlightLog
from core import Telemetry

def frame(done=0,total=2,text='Deliver 1/5 boxes to Area18',cid='delivery',title='Cargo delivery',revision=1):
    d={'contract_id':cid,'title':title,'giver_name':'Covlex','objectives_completed':done,'objectives_total':total}
    if text is not None:d['current_objective']={'text':text}
    return {'game':{'state':'GAME_STATE_IN_GAME'},'actor':{'state':{'player_name':'Captain','tracked_contract':{'revision':revision,'details':d}}}}

def no_contract():
    return {'game':{'state':'GAME_STATE_IN_GAME'},'actor':{'state':{'player_name':'Captain'}}}

class MissionTests(unittest.TestCase):
    def setUp(self):self.m=Missions(random.Random(4))
    def tick(self,t,f=None,conn=1,ready=True,professional=False,enabled=True):
        self.m.observe(frame() if f is None else f,conn,t,enabled)
        if ready:return self.m.take(t,professional,enabled)
    def test_tracking_real_objective_and_counts(self):
        line=self.tick(0)
        self.assertIn('Mission tracked: Cargo delivery',line)
        self.assertIn('Deliver 1 of 5 boxes to Area18',line)
        self.assertIn('0 of 2',line)
        self.assertIsNone(self.tick(20))
    def test_text_progress_with_same_count(self):
        self.tick(0)
        self.assertIsNone(self.tick(1,frame(text='Deliver 2/5 boxes to Area18')))
        line=self.tick(4,frame(text='Deliver 2/5 boxes to Area18'))
        self.assertIn('Mission update',line);self.assertIn('2 of 5 boxes',line)
        self.assertIsNone(self.tick(20,frame(text='Deliver 2/5 boxes to Area18')))
    def test_progress_coalesces(self):
        self.tick(0,frame(total=5))
        self.assertIsNone(self.tick(1,frame(done=1,total=5,text='Return to ship')))
        self.assertIsNone(self.tick(2,frame(done=2,total=5,text='Approach station')))
        line=self.tick(5,frame(done=2,total=5,text='Approach station'))
        self.assertIn('2 of 5',line);self.assertIn('Approach station',line)
    def test_completion_once_then_retrack(self):
        self.tick(0);self.tick(1,frame(done=1))
        self.assertIn('All tracked objectives completed',self.tick(2,frame(done=2,text=None)))
        self.assertIsNone(self.tick(20,frame(done=2,text=None)))
        self.tick(21,no_contract());self.assertIn('Mission tracked',self.tick(22))
        self.assertIn('All tracked objectives completed',self.tick(23,frame(done=2)))
    def test_completion_deferred_survives_untrack(self):
        self.tick(0)
        self.tick(1,frame(done=2),ready=False)
        self.tick(2,no_contract(),ready=False)
        self.assertIn('All tracked objectives completed',self.tick(9,no_contract()))
        self.assertIsNone(self.tick(10,no_contract()))
    def test_untrack_no_success_and_cancels_stale_brief(self):
        self.tick(0,ready=False)
        self.assertIsNone(self.tick(1,no_contract()))
        self.tick(2)
        self.assertIsNone(self.tick(3,no_contract()))
    def test_missing_details_never_claim_success(self):
        self.tick(0);f=frame();f['actor']['state']['tracked_contract']={'revision':2}
        self.assertIsNone(self.tick(2,f))
        self.assertIsNone(self.tick(3,{}))
        self.assertIsNone(self.tick(4,f))
        self.assertIn('All tracked objectives completed',self.tick(5,frame(done=2,revision=2)))
    def test_reconnect_rebaseline(self):
        self.tick(0)
        self.assertIsNone(self.tick(1,{},conn=2))
        self.assertIsNone(self.tick(2,frame(done=2),conn=2))
    def test_new_contract_abandons_old(self):
        self.tick(0,ready=False)
        self.assertIn('New contract',self.tick(1,frame(cid='b',title='New contract')))
    def test_missing_id_and_counts(self):
        f=frame(cid='',title='Delivery',done=0,total=0,text=None)
        line=self.tick(0,f)
        self.assertIn('Delivery',line);self.assertIn('not yet reported',line)
        self.assertNotIn('0 of 0',line)
    def test_count_shrink_not_success(self):
        self.tick(0,frame(done=2,total=4))
        self.assertIsNone(self.tick(1,frame(done=2,total=2)))
        line=self.tick(5,frame(done=2,total=2))
        self.assertIn('Mission update',line);self.assertNotIn('All tracked objectives',line)
    def test_flicker_after_completion_no_second_celebration(self):
        self.tick(0);self.assertIn('All tracked objectives',self.tick(1,frame(done=2)))
        self.tick(2,frame(done=1));result=self.tick(3,frame(done=2))
        self.assertIsNone(result)
    def test_professional_and_toggle(self):
        self.tick(0,enabled=False)
        self.assertIsNone(self.tick(1,enabled=True))
        line=self.tick(2,frame(done=2),professional=True)
        self.assertTrue(line.endswith('Excellent work.'))
    def test_confirmed_success_preserves_contract_for_dynamic_celebration(self):
        self.tick(0)
        self.tick(1,frame(done=2),ready=False)
        line=self.tick(2,no_contract())
        self.assertIn('The reported objectives are done. Leave the story until we are parked.',line)
        self.assertEqual(self.m.last_completed_contract.title,'Cargo delivery')
        self.assertEqual(self.m.last_completed_contract.counts,(2,2))
    def test_flightlog_defers_mission_but_tracks(self):
        with tempfile.TemporaryDirectory() as d:
            l=FlightLog(Path(d)/'log.json')
            self.assertIsNone(l.update(frame(),1,now=0,mission_ready=False))
            self.assertIn('Mission tracked',l.update(frame(),1,now=1))
            self.assertIsNone(l.update(frame(done=2),1,now=2,mission_ready=False))
            self.assertIn('All tracked objectives completed',l.update(no_contract(),1,now=3))
    def test_revision_cache_survives_actor_gap_not_changed_revision(self):
        t=Telemetry(Path('sc_official_5_0.desc'))
        t.accept(frame(revision=1))
        t.accept({'game':{'state':'GAME_STATE_IN_GAME'}})
        f=frame(revision=1);f['actor']['state']['tracked_contract'].pop('details')
        t.accept(f)
        self.assertIn('details',t.snapshot()['actor']['state']['tracked_contract'])
        f=frame(revision=2);f['actor']['state']['tracked_contract'].pop('details')
        t.accept(f)
        self.assertNotIn('details',t.snapshot()['actor']['state']['tracked_contract'])
        t.accept(frame(revision=2,text='Return'))
        t.accept(no_contract())
        f=frame(revision=2);f['actor']['state']['tracked_contract'].pop('details')
        t.accept(f)
        self.assertNotIn('details',t.snapshot()['actor']['state']['tracked_contract'])
    def test_completion_between_gui_polls(self):
        import time
        t=Telemetry(Path('sc_official_5_0.desc'))
        with tempfile.TemporaryDirectory() as d:
            l=FlightLog(Path(d)/'log.json')
            t.accept(frame())
            snap,events,conn=t.snapshot_with_missions()
            self.assertIn('Mission tracked',l.update(snap,conn,now=time.monotonic(),mission_updates=events))
            # Game removes the tracked contract before Tk next polls.
            t.accept(frame(done=2,revision=2));t.accept(no_contract())
            snap,events,conn=t.snapshot_with_missions()
            self.assertEqual(len(events),2)
            self.assertIn('All tracked objectives completed',l.update(snap,conn,now=time.monotonic(),mission_updates=events))
            snap,events,conn=t.snapshot_with_missions()
            self.assertFalse(events)
            self.assertIsNone(l.update(snap,conn,now=time.monotonic(),mission_updates=events))
