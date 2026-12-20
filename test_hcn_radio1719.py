import unittest,time,threading
from hcn_radio import Radio,STATIONS,parse_radio,effective_volume

def until(predicate,timeout=2):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        if predicate():return True
        time.sleep(.015)
    return False

class FakePlayer:
    def __init__(self):
        self.urls=[];self.levels=[];self.stops=0;self.closed=False
    def tune(self,url,level):self.urls.append(url);self.levels.append(level)
    def level(self,value):self.levels.append(value);return True
    def state(self):return 'playing'
    def stop(self):self.stops+=1
    def close(self):self.closed=True

class RadioTests(unittest.TestCase):
    def test_voice_commands(self):
        for phrase,action in [('Play radio!','play'),('next radio station','next'),('stop radio','stop'),('previous station','previous')]:
            self.assertEqual(parse_radio(phrase),action)
        self.assertIsNone(parse_radio('how does the radio work'))
        self.assertIsNone(parse_radio('turn off shields'))
    def test_duck_relative_to_radio_volume(self):
        self.assertEqual(effective_volume(70,True),56)
        self.assertEqual(effective_volume(70,False),70)
        self.assertEqual(effective_volume(0,True),0)
        self.assertEqual(effective_volume(100,True),80)
    def test_duck_rounding_and_bounds(self):
        for base,expected in [(1,1),(21,17),(35,28),(50,40),(99,79),(101,80),(-5,0)]:
            self.assertEqual(effective_volume(base,True),expected)
        self.assertEqual(effective_volume(35,False),35)
    def test_all_live_station_urls(self):
        self.assertEqual(len(STATIONS),5)
        self.assertEqual([s[0] for s in STATIONS],['Radio One','Radio Two','Investigative','Beats','Classical'])
        self.assertEqual([s[2] for s in STATIONS],['https://hcnradio.ddns.me/stream/%s/'%n for n in range(1,6)])
    def test_player_thread_tune_duck_restore_switch_stop(self):
        p=FakePlayer();held=threading.Event();r=Radio(70,held.is_set,backend=lambda:p)
        try:
            self.assertEqual(r.status,'OFF');self.assertEqual(p.urls,[])
            r.command('play');self.assertTrue(until(lambda:r.status.startswith('ON AIR')))
            self.assertEqual(p.urls,[STATIONS[0][2]])
            r.command('play');self.assertEqual(p.urls,[STATIONS[0][2]])
            held.set();self.assertTrue(until(lambda:p.levels[-1]==56))
            r.set_volume(50);self.assertTrue(until(lambda:p.levels[-1]==40))
            held.clear();self.assertTrue(until(lambda:p.levels[-1]==50))
            for i in [1,2,3,4,0]:
                r.command('next');self.assertTrue(until(lambda:p.urls[-1]==STATIONS[i][2]))
            r.command('previous');self.assertTrue(until(lambda:p.urls[-1]==STATIONS[4][2]))
            before=p.stops;r.command('stop');self.assertEqual(r.status,'OFF')
            self.assertTrue(until(lambda:p.stops>before))
        finally:r.close()
        self.assertTrue(until(lambda:p.closed))
    def test_missing_vlc_fails_gracefully_retry(self):
        def bad():raise RuntimeError('Install VLC')
        r=Radio(backend=bad)
        try:
            r.command('play');self.assertTrue(until(lambda:'Install VLC' in r.status))
            r.command('play');self.assertTrue(until(lambda:'Install VLC' in r.status))
        finally:r.close()
