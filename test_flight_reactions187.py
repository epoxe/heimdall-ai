import unittest
from flight_reactions import FlightReactions, DEPLOYED, RETRACTED

def frame():
    return {'game':{'state':'GAME_STATE_IN_GAME'},'actor':{'state':{'crew_role':'ACTOR_CREW_ROLE_PILOT','seat_name':'pilot'}},'vehicle':{'state':{'class_name':'TestShip','type':'VEHICLE_TYPE_SPACESHIP','power':{'powerplants':True},'master_mode':{'mode':'VEHICLE_MASTER_MODE_NAVIGATION'},'flight':{'state':{'gear':RETRACTED,'is_landed':False},'settings':{'ifcs_coupled':{'enabled':True,'active':True},'ifcs_g_safe':{'enabled':True,'active':True}}}}}}

class ReactionsTests(unittest.TestCase):
    def setUp(self):
        self.r=FlightReactions();self.f=frame();self.v=self.f['vehicle']['state'];self.s=self.v['flight']['state'];self.settings=self.v['flight']['settings']
    def update(self,t,**kw):return self.r.update(self.f,kw.pop('connection',1),now=t,**kw)
    def transition(self,mutate,expect):
        self.assertIsNone(self.update(0))
        mutate()
        self.assertIsNone(self.update(1))
        self.assertIn(expect,self.update(2))
        self.assertIsNone(self.update(3))
    def test_gear(self):self.transition(lambda:self.s.update(gear=DEPLOYED),'fully deployed')
    def test_landing(self):self.transition(lambda:self.s.update(is_landed=True),'Touchdown confirmed')
    def test_decoupled(self):self.transition(lambda:self.settings['ifcs_coupled'].update(active=False),'Decoupled')
    def test_gsafe(self):self.transition(lambda:self.settings['ifcs_g_safe'].update(active=False),'G-safe disabled')
    def test_master_mode(self):self.transition(lambda:self.v['master_mode'].update(mode='VEHICLE_MASTER_MODE_STEALTH'),'Stealth master mode')
    def test_missing_reconnect_and_power(self):
        self.update(0)
        self.s.pop('gear');self.update(1);self.s['gear']=DEPLOYED
        self.assertIsNone(self.update(2));self.assertIsNone(self.update(3))
        self.s['gear']=RETRACTED;self.assertIsNone(self.update(4,connection=2));self.assertIsNone(self.update(5,connection=2))
        self.v['power']['powerplants']=False;self.update(6,connection=2)
        self.v['power']['powerplants']=True;self.s['gear']=DEPLOYED
        self.assertIsNone(self.update(7,connection=2));self.assertIsNone(self.update(8,connection=2))
    def test_busy_defers_and_danger_drops(self):
        self.update(0);self.s['gear']=DEPLOYED;self.update(1,ready=False);self.assertIsNone(self.update(2,ready=False))
        self.assertIn('deployed',self.update(3))
        self.settings['ifcs_g_safe']['active']=False;self.update(20,danger=True);self.assertIsNone(self.update(21,danger=True));self.assertIsNone(self.update(22))
    def test_no_chatter_on_unsettled_gear(self):
        self.update(0);self.s['gear']=DEPLOYED;self.update(1);self.s['gear']=RETRACTED;self.assertIsNone(self.update(2));self.assertIsNone(self.update(3))
    def test_priority_and_global_rate(self):
        self.update(0);self.s.update(gear=DEPLOYED,is_landed=True);self.update(1)
        self.assertIn('Touchdown',self.update(2));self.assertIsNone(self.update(3));self.assertIn('gear',self.update(14))
    def test_bundled_descriptor_can_supply_all_five_categories(self):
        from core import Telemetry
        from pathlib import Path
        from google.protobuf.json_format import MessageToDict
        from flight_reactions import observed
        _,_,msg=Telemetry(Path('sc_official_5_0.desc')).schema()
        m=msg();m.game.state=3
        m.actor.state.crew_role=1
        v=m.vehicle.state;v.name='Test Ship';v.type=1;v.power.powerplants=True
        v.flight.state.gear=3;v.flight.state.is_landed=True
        v.flight.settings.ifcs_coupled.enabled=True;v.flight.settings.ifcs_coupled.active=True
        v.flight.settings.ifcs_g_safe.enabled=True;v.flight.settings.ifcs_g_safe.active=False
        v.master_mode.mode=1
        ident,values=observed(MessageToDict(m,preserving_proto_field_name=True,always_print_fields_with_no_presence=True))
        self.assertIsNotNone(ident)
        self.assertEqual(values,{'gear':'down','landed':True,'coupled':True,'g_safe':False,'master':'NAV'})
