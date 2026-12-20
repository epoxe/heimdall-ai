import unittest,threading,time
from unittest.mock import Mock
from hcn_metadata import fetch_track,parse_station,parse_network,STATION_IDS
from hcn_radio import Radio
from radio_tracks import Track
from test_hcn_radio1719 import FakePlayer,until

class WebMetadataTests(unittest.TestCase):
    def test_exact_provider_mapping_and_structured_data(self):
        for station,(private,public) in STATION_IDS.items():
            response={'station':private,'success':True,'playing':True,'artist':'Band &amp; Co','title':'Song - Live','streamTitle':'Band &amp; Co - Song - Live'}
            get=Mock(return_value=response)
            self.assertEqual(fetch_track(station,get),Track('Band & Co','Song - Live'))
            self.assertTrue(get.call_args.args[0].endswith('station='+private))
        self.assertEqual(STATION_IDS['Beats'],('music','beats'))
    def test_network_fallback(self):
        get=Mock(side_effect=[OSError('endpoint unavailable'),{'stations':[{'stationId':'radio-one','status':'online','nowPlaying':{'artist':'Band','title':'Song'}},{'stationId':'beats','status':'online','nowPlaying':{'artist':'Other','title':'Beat'}}]}])
        self.assertEqual(fetch_track('Beats',get),Track('Other','Beat'))
        self.assertTrue(get.call_args.args[0].endswith('/api/v1/broadcast/now-playing'))
    def test_unknown_station_and_offline(self):
        with self.assertRaises(ValueError):parse_station({'station':'radio2','success':True,'playing':True},'Radio One')
        self.assertIsNone(parse_station({'station':'radio1','success':True,'playing':False,'title':'Stale','artist':'Artist'},'Radio One'))
        self.assertIsNone(parse_network({'stations':[{'stationId':'radio-one','status':'offline','nowPlaying':{'title':'Live Broadcast'}}]},'Radio One'))
        self.assertIsNone(parse_station({'station':'radio1','success':True,'playing':True,'title':'Unknown','artist':''},'Radio One'))
    def test_web_updates_when_vlc_missing(self):
        p=FakePlayer();p.track=Mock(return_value=None)
        get=Mock(return_value=Track('Artist','First'))
        r=Radio(backend=lambda:p,metadata_fetch=get,metadata_interval=.12)
        try:
            time.sleep(.15);get.assert_not_called()
            r.command('play');self.assertTrue(until(lambda:r.track[1]==Track('Artist','First')))
            serial=r.track[0];get.return_value=Track('Artist','Second')
            self.assertTrue(until(lambda:r.track[1]==Track('Artist','Second')))
            self.assertNotEqual(serial,r.track[0]);r.command('stop');self.assertEqual(r.track,(None,None))
            time.sleep(.15);calls=get.call_count;time.sleep(.25);self.assertEqual(get.call_count,calls)
        finally:r.close()
    def test_network_does_not_block_radio_and_stale_response_discarded(self):
        p=FakePlayer();p.track=Mock(return_value=None)
        enter=threading.Event();release=threading.Event();duck=threading.Event()
        def get(station):
            if station=='Radio One':
                enter.set();release.wait(2);return Track('Old','Wrong station')
            return Track('New','Correct station')
        r=Radio(base=50,duck=duck.is_set,backend=lambda:p,metadata_fetch=get,metadata_interval=.1)
        try:
            r.command('play');self.assertTrue(enter.wait(2))
            duck.set();self.assertTrue(until(lambda:p.levels[-1]==40))
            r.command('next');self.assertTrue(until(lambda:r.status.startswith('ON AIR | Radio Two')))
            release.set();self.assertTrue(until(lambda:r.track[1]==Track('New','Correct station')))
            self.assertNotEqual(r.track[1],Track('Old','Wrong station'))
            r.command('stop');self.assertEqual(r.track,(None,None))
        finally:release.set();r.close()
    def test_vlc_fallback_if_hcn_unavailable(self):
        p=FakePlayer();p.track=Mock(return_value=Track('VLC','Available'))
        r=Radio(backend=lambda:p,metadata_fetch=Mock(side_effect=OSError('offline')),metadata_interval=.1)
        try:
            r.command('play');self.assertTrue(until(lambda:r.track[1]==Track('VLC','Available')))
            self.assertTrue(r.status.startswith('ON AIR'))
        finally:r.close()
