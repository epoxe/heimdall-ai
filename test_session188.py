import queue
import unittest
from pathlib import Path
from unittest.mock import patch
from session_stats import SessionStats, is_session_query
from core import Telemetry
from app import App

def frame(balance='1000',done=0,model='Arrow',seq=1,landed=False,role='ACTOR_CREW_ROLE_PILOT',game='GAME_STATE_IN_GAME'):
    return {'header':{'sequence':seq},'game':{'state':game},
        'actor':{'state':{'player_name':'Captain','crew_role':role,'uec_balance':balance,
            'tracked_contract':{'revision':1,'details':{'contract_id':'m1','title':'Delivery','objectives_completed':done,'objectives_total':2}}}},
        'vehicle':{'state':{'type':'VEHICLE_TYPE_SPACESHIP','class_name':model,'name':model,'flight':{'state':{'is_landed':landed}}}}}

class SessionTests(unittest.TestCase):
    def test_full_session(self):
        s=SessionStats()
        for t,f in enumerate((frame(),frame('1800',1),frame('1500',2,model='Polaris'),frame('2000',2,model='Polaris'))):
            s.observe(f,1,t)
        d=s.snapshot()
        self.assertEqual(d['seconds'],3)
        self.assertEqual(len(d['ships']),2)
        self.assertEqual(d['missions'],['Delivery'])
        self.assertEqual((d['gained'],d['lost'],d['net'],d['balance_net']),(1300,300,1000,1000))
        report,spoken=s.report()
        self.assertIn('1,300',report);self.assertIn('300 credits',spoken);self.assertIn('2 distinct ship models',spoken)
    def test_excludes_loading_and_disconnects(self):
        s=SessionStats()
        s.observe(frame(),1,0);s.observe(frame(),1,1)
        s.observe(frame(game='GAME_STATE_LOADING'),1,2)
        s.observe(frame(),1,10);s.observe(frame(),1,11)
        s.observe(frame(),2,20);s.observe(frame(),2,21)
        s.observe(frame(),2,60);s.observe(frame(),2,61)
        self.assertEqual(s.snapshot()['seconds'],4)
    def test_balance_gap_and_reconnect(self):
        s=SessionStats();s.observe(frame('1000'),1,0);s.observe(frame('1200'),1,1)
        s.observe(frame('1700'),2,2);s.observe(frame('1600'),2,3)
        d=s.snapshot()
        self.assertEqual((d['gained'],d['lost'],d['net'],d['balance_net']),(200,100,100,600))
        self.assertEqual(d['gap_changes'],1)
    def test_missing_balance_does_not_become_zero(self):
        s=SessionStats();s.observe(frame('1000'),1,0);s.observe(frame(None),1,1)
        s.observe(frame('500'),1,2);s.observe(frame('0'),1,3)
        self.assertEqual(s.snapshot()['lost'],500);self.assertEqual(s.snapshot()['balance_net'],-1000)
    def test_only_actual_flying_pilot_and_distinct_model(self):
        s=SessionStats();s.observe(frame(landed=True),1,0)
        s.observe(frame(role='ACTOR_CREW_ROLE_GUNNER'),1,1)
        self.assertFalse(s.snapshot()['ships'])
        s.observe(frame(),1,2)
        f=frame();f['vehicle']['state']['name']='Renamed Arrow';s.observe(f,1,3)
        self.assertEqual(s.snapshot()['ships'],[('Arrow','Renamed Arrow')])
    def test_no_inferred_completion_or_duplicate(self):
        s=SessionStats();s.observe(frame(done=2),1,0);s.observe(frame(done=2),1,1)
        self.assertFalse(s.snapshot()['missions'])
        s.observe(frame(done=1),1,2);s.observe(frame(done=2),2,3)
        self.assertFalse(s.snapshot()['missions'])
        s.observe(frame(done=1),2,4);s.observe(frame(done=2),2,5)
        s.observe(frame(done=1),2,6);s.observe(frame(done=2),2,7)
        self.assertEqual(s.snapshot()['missions'],['Delivery'])
    def test_raw_stream_catches_fast_updates_and_ignores_duplicate_sequences(self):
        telemetry=Telemetry(Path('sc_official_5_0.desc'))
        f0=frame('1000',1,seq=1);f1=frame('1500',2,seq=2)
        f2=frame('1100',seq=3);f2['actor']['state'].pop('tracked_contract')
        with patch('core.time.monotonic',side_effect=[0,0.1,0.2,0.3]):
            telemetry.accept(f0);telemetry.accept(f1);telemetry.accept(f1);telemetry.accept(f2)
        d=telemetry.session.snapshot()
        self.assertEqual((d['gained'],d['lost'],d['net']),(500,400,100))
        self.assertEqual(d['missions'],['Delivery'])
    def test_button_voice_intents_and_local_handler(self):
        for phrase in ('session summary','Heimdall, session report','give me a session summary','how long have i played this session','session summary since start'):
            self.assertTrue(is_session_query(phrase),phrase)
        self.assertFalse(is_session_query('what is the session password'))
        a=App.__new__(App);a.telemetry=Telemetry(Path('sc_official_5_0.desc'));a.events=queue.Queue()
        a.telemetry.session.observe(frame(),1,0)
        answer=a.handle('session summary')
        self.assertIn('Since startup',answer)
        self.assertIn('SESSION SUMMARY',a.events.get()[1])
    def test_empty_report(self):
        self.assertIn('No gameplay telemetry',SessionStats().report()[1])
