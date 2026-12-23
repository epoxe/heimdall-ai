import unittest, random
from unittest.mock import Mock
from ship_personality import classify,reaction
from flight_events import Flight
from droid_chirps import LaughClock,split_humor,synthesize_sound,HUMOR_MARKER
from pathlib import Path
import wave,struct

def frame(name,kind=1):
    return {'actor':{'state':{'player_name':'Epoxe'}},'vehicle':{'state':{'class_name':name,'name':name,'type':kind}}}
class Boarding(unittest.TestCase):
    def test_categories(self):
        cases={'RSI_Polaris':'elite','AEGS_Idris_M':'elite','RSI_Perseus':'elite','ANVL_Arrow':'small','RSI_Aurora_MR':'small','DRAK_Cutter':'small','MISC_Prospector':'mining','ARGO_MOLE':'mining','DRAK_Vulture':'salvage','AEGS_Reclaimer':'salvage','ORIG_890Jump':'large','MISC_Hull_C':'large','MISC_Hull_A':'industrial','CRUS_C1_Spirit':'medium','RSI_Constellation_Taurus':'medium','UNKNOWN_Ship':'unknown'}
        for name,group in cases.items():
            with self.subTest(name=name):self.assertEqual(classify(frame(name)['vehicle']['state'])[0],group)
    def test_ground_not_ship(self):
        self.assertIsNone(classify(frame('RSI_Ursa',2)['vehicle']['state']))
    def test_defer_then_emit_once_and_different_ship(self):
        f=Flight(random.Random(2))
        a=frame('RSI_Polaris');b=frame('ANVL_Arrow')
        self.assertIsNone(f.update(a,False,now=0))
        self.assertIsNone(f.update(a,False,now=2))
        self.assertIn('Polaris',f.update(a,True,now=15)[1].facts['ship'])
        self.assertIsNone(f.update(a,True,now=16))
        self.assertIsNone(f.update(b,True,now=17))
        self.assertIn('Arrow',f.update(b,True,now=19)[1].facts['ship'])
    def test_exit_and_reboard_same_model(self):
        f=Flight(random.Random(1));a=frame('RSI_Polaris')
        f.update(a,now=0);self.assertIsNotNone(f.update(a,now=2))
        pilot={'actor':{'state':{'player_name':'Epoxe'}}}
        f.update(pilot,now=4);f.update(pilot,now=17)
        f.update(a,now=19);self.assertIsNotNone(f.update(a,now=21))
    def test_no_late_comment_for_other_ship(self):
        f=Flight(random.Random(2));a=frame('RSI_Polaris');b=frame('ANVL_Arrow')
        f.update(a,False,now=0);f.update(a,False,now=2)
        self.assertIsNone(f.update(b,True,now=3))
        self.assertIn('Arrow',f.update(b,True,now=5)[1].facts['ship'])
    def test_professional_and_roast_disabled(self):
        ship=frame('ANVL_Arrow')['vehicle']['state']
        self.assertIn('detected',reaction(ship,random.Random(2),professional=True))
        self.assertEqual(reaction(ship,random.Random(2),roast=False).kind,'ship')
    def test_unique_deck_boundary(self):
        ship=frame('DRAK_Vulture')['vehicle']['state']
        first=reaction(ship,random.Random(1));second=reaction(ship,random.Random(1),last=first)
        self.assertEqual(first,second)
        self.assertEqual(first.kind,'ship')
        self.assertEqual(first.facts['ship_group'],'salvage')
class Audio(unittest.TestCase):
    def test_clips_are_actual_samples(self):
        for kind,name in [('received','B3_Dark_Computer.wav'),('laugh','R5_Sinister_Heavy_Laugh.wav')]:
            with wave.open(str(Path(__file__).parent/'Sound_Previews'/name),'rb') as f:
                rate=f.getframerate();expected=f.readframes(f.getnframes())
            actual=synthesize_sound(kind,rate)
            self.assertEqual(actual[2:-2],expected[2:-2])
            self.assertFalse(any(synthesize_sound(kind,rate,0)))
    def test_laugh_limiter(self):
        clock=LaughClock(Mock(random=lambda:0.1))
        self.assertFalse(clock.poll(0,False,True))
        self.assertFalse(clock.poll(1,True,False))
        self.assertFalse(clock.poll(2,True,True,False))
        self.assertTrue(clock.poll(3,True,True))
        self.assertFalse(clock.poll(92,True,True))
        self.assertTrue(clock.poll(93,True,True))
        self.assertFalse(LaughClock(Mock(random=lambda:.9)).poll(0,True,True))
    def test_marker_removed(self):
        self.assertEqual(split_humor('Nice landing.\n'+HUMOR_MARKER),('Nice landing.',True))
        self.assertEqual(split_humor('Shields low.'),('Shields low.',False))
        self.assertEqual(split_humor(HUMOR_MARKER+' Shields low.'),('Shields low.',False))
