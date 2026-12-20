import json, tempfile, unittest
from pathlib import Path
from core import DEFAULT, load_config
from voice_activation import wake_command
from hcn_radio import parse_radio

class HeimdallMigration(unittest.TestCase):
    def test_fresh_config(self):
        with tempfile.TemporaryDirectory() as d:
            c=load_config(Path(d)/'settings.json')
            self.assertIn('heimdall',c['wake_words'])
            self.assertNotIn('wraith',c['wake_words'])
            self.assertEqual(c['ptt_vk'],164)
    def test_previous_preferences_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'settings.json'
            saved=dict(DEFAULT)
            saved.update(wake_words=['wraith','wrath','computer','captain'],ptt_vk=120,voice_mode='Push-to-talk',radio_volume=72,voice_volume=.41,web_search=True)
            p.write_text(json.dumps(saved))
            c=load_config(p)
            self.assertNotIn('wraith',c['wake_words'])
            self.assertNotIn('wrath',c['wake_words'])
            self.assertIn('captain',c['wake_words'])
            self.assertIn('heimdall',c['wake_words'])
            for key in ('ptt_vk','voice_mode','radio_volume','voice_volume','web_search'):
                self.assertEqual(c[key],saved[key])
            self.assertEqual(load_config(p),c)
    def test_wake(self):
        w=DEFAULT['wake_words']
        for text in ('Heimdall status report','Hey Heimdall, status report','heim doll status report','Computer status report'):
            self.assertEqual(wake_command(text,w,10),('status report',0))
        self.assertEqual(wake_command('Wraith status report',w,10),(None,0))
        self.assertEqual(wake_command('Heimdall',w,10),(None,20))
        self.assertEqual(wake_command('status report',w,15,20),('status report',0))
