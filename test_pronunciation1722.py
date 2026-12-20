import unittest, tempfile, json
from pathlib import Path
from unittest.mock import Mock
from types import SimpleNamespace
from speech_text import speech_text
from pronunciation import normalize_pronunciation,roman_value
from ship_alerts import play_warning
from core import load_config, DEFAULT

class PronunciationTests(unittest.TestCase):
    def test_places(self):
        for label,expected in [('NYX I','Nix one'),('Nyx 1','Nix one'),('NYX_I','Nix one'),('Nyx-I','Nix one'),('Nyx i','Nix one'),('Nix I','Nix one'),('Nyx II','Nix two'),('Nyx Ⅲ','Nix three'),('Stanton IV','Stanton four'),('Idris IX','Idris nine')]:
            self.assertEqual(speech_text(label),expected+'.')
    def test_history(self):
        self.assertEqual(speech_text('Messer XI and Chapter XII.'),'Messer eleven and Chapter twelve.')
        self.assertEqual(speech_text('Chapter MMXXVI.'),'Chapter two thousand twenty six.')
        self.assertEqual(speech_text('Hornet Mk II.'),'Hornet Mark two.')
    def test_preserve_pronouns_and_designators(self):
        text='Captain, I recommend the XL-1. I will MIX fuel. IV fluids and F7C remain available.'
        self.assertEqual(speech_text(text),text)
        self.assertEqual(normalize_pronunciation('In Nyx I think we can dock.'),'In Nix I think we can dock.')
    def test_invalid_roman(self):
        self.assertIsNone(roman_value('IIII'))
        self.assertIsNone(roman_value('IC'))
        self.assertEqual(roman_value('MCMXCIX'),1999)
    def test_raw_log_unchanged(self):
        original='**NYX I**'
        self.assertEqual(speech_text(original),'Nix one.')
        self.assertEqual(original,'**NYX I**')
    def test_priority_voice(self):
        voice=Mock()
        app=SimpleNamespace(cfg={},volume=1,alert_audio=Mock(),alert_stop=Mock())
        play_warning(app,voice,'Warning at NYX I.',0)
        self.assertEqual(voice.speak.call_args.args[0],'Warning at Nix one.')
    def test_legacy_settings_cannot_reenable_beeps(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'settings.json'
            retired=('ambient_chirps','event_sounds','voice_radio','voice_alert_cue')
            path.write_text(json.dumps(dict(DEFAULT,**dict.fromkeys(retired,True))))
            cfg=load_config(path)
            for key in retired:
                self.assertNotIn(key,cfg)
                self.assertNotIn(key,json.loads(path.read_text()))
            self.assertTrue(cfg['command_chirps'])
            self.assertTrue(cfg['laugh_sounds'])
