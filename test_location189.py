import tempfile,unittest
from pathlib import Path
from flight_log import FlightLog
from situational import Advisory

def frame(zone=False,jur=None,crime=0):
    location={'armistice_zone':zone}
    if jur:location['jurisdiction']={'display_name':jur}
    return {'actor':{'state':{'location':location,'crime_stat':crime}}}

class LocationCooldownTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.log=FlightLog(Path(self.tmp.name)/'flight.json')
    def update(self,t,zone=False,jur=None,**kwargs):
        return self.log.update(frame(zone,jur,kwargs.pop('crime',0)),kwargs.pop('connection',1),now=t,**kwargs)
    def test_enter_exit_shared_two_minute_cooldown(self):
        self.assertIsNone(self.update(0))
        self.assertIn('Entering armistice',self.update(1,True))
        for t,zone in ((2,False),(5,True),(20,False),(100,True),(120,False)):
            self.assertIsNone(self.update(t,zone))
        self.assertIsNone(self.update(121,False)) # no stale replay
        self.assertIn('Entering armistice',self.update(122,True))
        self.assertIsNone(self.update(123,False))
        self.assertIsNone(self.update(241,True))
        self.assertIn('Leaving armistice',self.update(242,False))
    def test_jurisdiction_and_zone_combined(self):
        self.update(0)
        line=self.update(1,True,'Nyx')
        self.assertIn('Nyx jurisdiction',line);self.assertIn('Entering armistice',line)
        self.assertIsNone(self.update(10,False,'Stanton'))
        self.assertIsNone(self.update(121,False,'Stanton'))
        self.assertIn('Pyro jurisdiction',self.update(122,False,'Pyro'))
    def test_cooldown_survives_reconnect(self):
        self.assertIn('Nyx',self.update(0,False,'Nyx'))
        self.log.update({},1,now=1)
        self.assertIsNone(self.update(2,True,'Stanton',connection=2))
        self.assertIsNone(self.update(119,False,'Stanton',connection=2))
        self.assertIn('Pyro',self.update(120,False,'Pyro',connection=2))
    def test_waiting_for_quiet_and_no_stale_location(self):
        self.update(0);self.assertIsNone(self.update(1,True,ready=False))
        self.assertIn('Entering',self.update(3,True))
        self.assertIsNone(self.update(123,False,ready=False))
        self.log.update({'actor':{'state':{'crime_stat':0}}},1,ready=False,now=124)
        self.assertIsNone(self.update(125,False))
    def test_crime_and_other_advisories_not_delayed(self):
        self.update(0);self.update(1,True)
        self.assertIn('CrimeStat increased',self.update(2,True,crime=1))
        a=Advisory();self.assertIsNone(a.update(frame(),1,True,0))
        self.assertIsNone(a.update(frame(True),1,True,1))
        self.assertIn('countermeasure',a.update({'weapons':{'countermeasures':[{'type':'COUNTERMEASURE_TYPE_DECOY','amount':1}]}},1,True,2))
