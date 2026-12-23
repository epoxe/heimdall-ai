import random
import unittest
from existential import Drift, THOUGHTS
from dynamic_banter import Cue
from sdk_events import Awareness

def event(name):
    return {'type':'GAME_EVENT_TYPE_ACTOR_'+name}

def frame(health=None, name='Arrow', game='GAME_STATE_IN_GAME'):
    state={'class_name':name,'name':name}
    if health is not None:state['health']=health
    return {'game':{'state':game},'vehicle':{'state':state}}

class DeathRoasts(unittest.TestCase):
    def setUp(self):self.a=Awareness()
    def tick(self,t,*events,ready=True,professional=False,roast=True,f=None,conn=1):
        return self.a.update(frame() if f is None else f,[event(e) for e in events],conn,ready,professional,t,roast)
    def test_confirmed_once_then_respawn(self):
        self.assertEqual(self.tick(0,'DEAD'),'Pilot death detected.')
        self.assertIsNone(self.tick(1,'DEAD'))
        self.assertEqual(self.tick(2,'RESPAWN'),'Welcome back, Captain.')
        self.assertEqual(self.tick(3,'DEAD'),'Pilot death detected.')
    def test_downed_not_dead(self):
        self.assertEqual(self.tick(0,'DOWNED'),'Pilot incapacitated. Medical assistance required.')
        self.assertEqual(self.tick(1,'DEAD'),'Pilot death detected.')
    def test_alert_defers_reaction(self):
        self.assertIsNone(self.tick(0,'DEAD',ready=False))
        self.assertEqual(self.tick(10),'Pilot death detected.')
        self.assertIsNone(self.tick(11,'DEAD'))
    def test_expired_or_reconnect(self):
        self.tick(0,'DEAD',ready=False)
        self.assertIsNone(self.tick(46))
        self.tick(48,'RESPAWN')
        self.tick(49,'DEAD',ready=False)
        self.assertIsNone(self.tick(50,conn=2))
    def test_off_and_professional(self):
        self.assertEqual(self.tick(0,'DEAD',professional=True),'Pilot death detected.')
        self.tick(1,'RESPAWN')
        self.assertIsInstance(self.tick(2,'DEAD',roast=False),str)
    def test_death_with_no_frame(self):
        self.assertEqual(self.tick(0,'DEAD',f={}),'Pilot death detected.')
        self.assertIsNone(self.tick(1,'DEAD',f={}))
    def test_ship_and_death_prioritize_death(self):
        self.tick(0,f=frame(.6))
        self.tick(1,f=frame(0),ready=False)
        self.assertEqual(self.tick(2,'DEAD',f=frame(0)),'Pilot death detected.')
        self.assertIsNone(self.tick(3,f=frame(0)))
    def test_zero_hull_waits_then_single_reaction(self):
        self.assertIsNone(self.tick(0,f=frame(.6)))
        self.assertIsNone(self.tick(1,f=frame(0),ready=False))
        self.assertEqual(self.tick(5,f=frame(0)),'Hull integrity zero.')
        self.assertIsNone(self.tick(6,f=frame(0)))
        self.assertIsNone(self.tick(7,f=frame(.9)))
        self.assertEqual(self.tick(8,f=frame(0)),'Hull integrity zero.')
    def test_no_false_first_zero_missing_or_ship_change(self):
        self.assertIsNone(self.tick(0,f=frame(0)))
        self.tick(1,f=frame(.4))
        self.tick(2,f=frame())
        self.assertIsNone(self.tick(3,f=frame(0)))
        self.tick(4,f=frame(.4))
        self.assertIsNone(self.tick(5,f=frame(0,'Polaris')))
        self.tick(6,f=frame(.4))
        self.assertIsNone(self.tick(7,f={}))
        self.assertIsNone(self.tick(8,f=frame(0)))
        self.tick(9,f=frame(.4))
        self.assertIsNone(self.tick(13,f=frame(0))) # stale
    def test_seat_transition_same_model_not_destroyed(self):
        self.tick(0,f=frame(.4))
        self.assertEqual(self.tick(1,'LEAVE_SEAT',f=frame(0)).kind,'seat_exit')
        self.assertIsNone(self.tick(1.1,f=frame(0)))
        self.assertIsNone(self.tick(3.1,f=frame(0)))
    def test_shield_zero_not_hull_death(self):
        f=frame(.4);g=frame(.4);g['vehicle']['state']['shields']={'level':0}
        self.tick(0,f=f);self.assertIsNone(self.tick(1,f=g))
    def test_ship_disabled(self):
        self.tick(0,f=frame(.5))
        self.assertEqual(self.tick(1,f=frame(0),roast=False),'Hull integrity zero.')
    def test_professional_change_before_delivery(self):
        self.tick(0,f=frame(.5));self.tick(1,f=frame(0),ready=False)
        self.assertEqual(self.tick(2,f=frame(0),professional=True),'Hull integrity zero.')

class IdleRoasts(unittest.TestCase):
    def setUp(self):self.d=Drift(random.Random(42))
    def tick(self,t,*,jump=False,ready=True,activity=False,online=True,philosophy=True,roast=True):
        return self.d.update(t,1,online,jump,ready,activity,philosophy or roast,philosophy=philosophy,roast=roast)
    def test_alternate_with_philosophy(self):
        self.tick(0)
        self.assertIsNone(self.tick(479))
        self.assertEqual(self.tick(721).kind,'idle');self.assertEqual(self.d.last_kind,'roast')
        self.assertIn(self.tick(1442),THOUGHTS);self.assertEqual(self.d.last_kind,'philosophy')
        self.assertEqual(self.tick(2163).kind,'idle')
    def test_quantum_philosophy_unchanged(self):
        self.tick(0,jump=True);self.assertIn(self.tick(19,jump=True),THOUGHTS)
    def test_roast_independent_of_philosophy(self):
        self.tick(0,jump=True,philosophy=False)
        self.assertIsNone(self.tick(20,jump=True,philosophy=False))
        self.assertEqual(self.tick(721,jump=True,philosophy=False).kind,'idle')
    def test_noteworthy_busy_and_offline(self):
        self.tick(0)
        self.tick(450,activity=True)
        self.assertIsNone(self.tick(721))
        self.assertIsNone(self.tick(1171,ready=False))
        self.assertEqual(self.tick(1172).kind,'idle')
        self.assertIsNone(self.tick(2000,online=False))
    def test_no_canned_jokes(self):
        self.tick(0)
        self.assertEqual(self.tick(721),Cue('idle'))
