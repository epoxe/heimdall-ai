import unittest,time,tempfile
from pathlib import Path
from unittest.mock import Mock
from radio_tracks import Track,parse_track,RadioCommentClock
from hcn_radio import Radio,VLCBackend
from dynamic_banter import Cue,DynamicBanter,Request
import test_dynamic_banter1724
from test_hcn_radio1719 import FakePlayer,until

class MetadataTests(unittest.TestCase):
    def test_icy_and_artist_fields(self):
        self.assertEqual(parse_track('Rush - Subdivisions'),Track('Rush','Subdivisions'))
        self.assertEqual(parse_track('', 'Rush', 'Subdivisions'),Track('Rush','Subdivisions'))
        self.assertEqual(parse_track('', '', 'Rush — Subdivisions'),Track('Rush','Subdivisions'))
        self.assertEqual(parse_track('Different song','Old artist','Old title'),Track('','Different song'))
        self.assertIsNone(parse_track('Live Broadcast',station='Radio One'))
        self.assertIsNone(parse_track('HCN-Radio One',station='Radio One'))
    def test_generation_and_stop_clear_track(self):
        r=Radio();r._playing=True;r._generation=3
        a=Track('Artist','Track');r._set_track(a,3);serial,_=r.track
        r._set_track(a,3);self.assertEqual(r.track,(serial,a))
        r._set_track(Track('Old','Stale'),2);self.assertEqual(r.track,(serial,a))
        r._set_track(Track('Next','Song'),3);self.assertNotEqual(r.track[0],serial)
        r._fail(3,'error');self.assertEqual(r.track,(None,None))
    def test_vlc_metadata_mapping(self):
        backend=VLCBackend.__new__(VLCBackend);backend.vlc=Mock();backend.vlc.Meta.NowPlaying='np';backend.vlc.Meta.Title='title';backend.vlc.Meta.Artist='artist';backend.media=Mock()
        backend.media.get_meta.side_effect=lambda key:{'np':'Band - Song','title':'HCN-Radio One','artist':''}[key]
        self.assertEqual(backend.track('Radio One'),Track('Band','Song'))
    def test_live_track_change_and_stop(self):
        player=FakePlayer();player.track=Mock(return_value=Track('Band','First'));r=Radio(backend=lambda:player)
        try:
            r.command('play');self.assertTrue(until(lambda:r.track[1]==Track('Band','First')))
            player.track.return_value=Track('Band','Second');self.assertTrue(until(lambda:r.track[1]==Track('Band','Second'),timeout=3))
            player.track.side_effect=RuntimeError('metadata unavailable');self.assertTrue(until(lambda:r.track[1] is None,timeout=3));self.assertTrue(r.status.startswith('ON AIR'))
            r.command('stop');self.assertEqual(r.track,(None,None))
        finally:r.close()
    def test_chance_delay_cooldown_and_expiry(self):
        c=RadioCommentClock(lambda:0,lambda a,b:600)
        self.assertIsNone(c.poll(0,1,True,True));self.assertIsNone(c.poll(4,1,True,True));self.assertEqual(c.poll(5,1,True,True),1)
        self.assertIsNone(c.poll(10,2,True,True));self.assertIsNone(c.poll(606,2,True,True))
        self.assertIsNone(c.poll(607,3,True,False));self.assertIsNone(c.poll(650,3,True,True));self.assertIsNone(c.poll(651,4,True,False));self.assertIsNone(c.poll(660,None,True,True))
        self.assertIsNone(c.poll(661,5,False,True))
    def test_gpt_reaction_prefers_creative_and_does_not_quote_lyrics(self):
        with tempfile.TemporaryDirectory() as d:
            b=DynamicBanter(Path(d)/'history.json');p=Mock();p.status.return_value='Using ChatGPT plan';p.ask.return_value='Rush on the radio. Finally, an intelligent choice in this cockpit.'
            self.assertIsNotNone(b.generate(p,'auto',Cue('radio',{'artist':'Rush','title':'Subdivisions','track_serial':3}),'Maximum sarcasm'))
            payload,model=p.ask.call_args.args;self.assertEqual(model,'creative');self.assertIn('Subdivisions',payload['instructions']);self.assertIn('Avoid quoting lyrics',payload['instructions']);self.assertNotIn('track_serial',payload['instructions'])
    def test_stale_comment_and_stop_invalidates_even_without_game(self):
        fixture=test_dynamic_banter1724.DeliveryTests();fixture.setUp();a=fixture.a;a.radio=Mock();a.radio.track=(3,Track('Band','Song'));now=time.monotonic()
        req=Request(Cue('radio',{'track_serial':3}),1,now+30)
        self.assertTrue(a.banter_valid(req,now,{}));a.radio.track=(4,Track('Band','Next'));self.assertFalse(a.banter_valid(req,now,{}));a.radio.track=(None,None);self.assertFalse(a.banter_valid(req,now,{}))
