import json, tempfile, unittest, random, struct
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from core import load_config, DEFAULT, NEW_INSTALL_AUDIO
from voice_fx import VoiceFX, RobotFX, TransmissionFX, WORLD_WEARY, WORLD_WEARY_DEFAULTS, pitch_ratio
from neural_voice import utterance_length
from ship_alerts import play_warning
from test_voice_fx import tone

class WorldWearyTests(unittest.TestCase):
    def test_new_install_default(self):
        with tempfile.TemporaryDirectory() as d:
            c=load_config(Path(d)/'settings.json')
            self.assertEqual({k:c[k] for k in WORLD_WEARY_DEFAULTS},WORLD_WEARY_DEFAULTS | {k:v for k,v in NEW_INSTALL_AUDIO.items() if k in WORLD_WEARY_DEFAULTS})
            self.assertEqual({k:c[k] for k in NEW_INSTALL_AUDIO}, {
                'voice_engine':'kokoro','kokoro_voice':'bm_lewis','neural_length_scale':.90,
                'voice_bass':.38,'tts_profile':'Gaming','tts_device':'CPU','speech_lead_ms':350})
            self.assertTrue(c['world_weary_migrated'])
    def test_existing_audio_defaults_not_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'settings.json'
            load_config(p)
            saved=json.loads(p.read_text())
            custom={'voice_engine':'neural','kokoro_voice':'bm_george','neural_length_scale':1.13,
                    'voice_bass':.12,'tts_profile':'Balanced','tts_device':'GPU','speech_lead_ms':600}
            saved.update(custom)
            p.write_text(json.dumps(saved))
            cfg=load_config(p)
            self.assertEqual({k:cfg[k] for k in custom},custom)
            self.assertEqual({k:json.loads(p.read_text())[k] for k in custom},custom)
    def test_upgrade_once_and_backup(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'settings.json'
            p.write_text(json.dumps({'voice_engine':'qwen','voice_engine_migrated':True,'voice_depth':'Very deep','neural_length_scale':.95,'normal_voice_speed_migrated':True,'voice_volume':.41,'radio_volume':53,'tts_device':'GPU','tts_profile':'Balanced','speech_lead_ms':600}))
            c=load_config(p)
            self.assertEqual(c['robot_voice'],WORLD_WEARY)
            self.assertEqual(c['voice_engine'],'kokoro')
            self.assertEqual(c['previous_voice_settings']['voice_engine'],'qwen')
            self.assertEqual(c['previous_voice_settings']['voice_depth'],'Very deep')
            for key,val in [('voice_volume',.41),('radio_volume',53),('tts_device','GPU'),('tts_profile','Balanced'),('speech_lead_ms',600)]:
                self.assertEqual(c[key],val)
            saved=json.loads(p.read_text());saved['robot_voice']='Heavy Cyborg';saved['voice_engine']='qwen';p.write_text(json.dumps(saved))
            self.assertEqual(load_config(p)['robot_voice'],'Heavy Cyborg')
            self.assertEqual(load_config(p)['voice_engine'],'qwen')
    def test_pace_and_urgent_caps(self):
        c=WORLD_WEARY_DEFAULTS
        ratio=pitch_ratio(c['voice_depth'])
        self.assertAlmostEqual(utterance_length(c)/ratio,1.03)
        self.assertAlmostEqual(utterance_length(c,excited=True)/ratio,.90)
        self.assertAlmostEqual(utterance_length(c,combat=True)/ratio,.88)
        self.assertAlmostEqual(utterance_length(c,critical=True)/ratio,.82)
    def test_warning_pace_keeps_same_voice(self):
        a=SimpleNamespace(cfg=dict(WORLD_WEARY_DEFAULTS),volume=.5,alert_audio=Mock(),alert_stop=Mock(),combat_active=False)
        v=Mock();rates=[]
        for rank in (0,1,2):
            play_warning(a,v,'Warning',rank)
            rates.append(v.config['neural_length_scale'])
            self.assertEqual(v.config['robot_voice'],WORLD_WEARY)
            self.assertFalse(v.config['voice_glitches']);self.assertFalse(v.config['voice_stutter'])
        self.assertEqual(rates,[.82,.86,.90])
        self.assertEqual(a.cfg['neural_length_scale'],1.03)
    def test_subtle_effects_less_modulated(self):
        light=RobotFX(8000,WORLD_WEARY);heavy=RobotFX(8000,'Heavy Cyborg')
        self.assertLess(light.mix[0],heavy.mix[0])
        self.assertLess(light.mix[1],heavy.mix[1])
        x=tone(.2)
        out=light.process(x);self.assertEqual(len(out),len(x));self.assertNotEqual(out,x)
        self.assertEqual(light.process(bytes(1600))[-100:],bytes(100))
        fx=TransmissionFX(8000,WORLD_WEARY,combat=True)
        self.assertEqual(fx.robot.profile,WORLD_WEARY)
        self.assertEqual(len(fx.process(x)),len(x))
    def test_rare_mild_faults_and_silence(self):
        fx=VoiceFX(random.Random(3));chunks=list(fx.blocks(tone(3),8000,subtle=True))
        self.assertFalse(any(fault for _,fault in chunks));self.assertGreater(fx.wait,20)
        fx.wait=0
        chunks=list(fx.blocks(tone(1),8000,subtle=True,protect_start=.45))
        self.assertFalse(any(fault for _,fault in chunks[:22]))
        self.assertTrue(any(fault for _,fault in chunks))
        self.assertLessEqual(abs(fx.offset),2)
        self.assertGreater(fx.wait,20)
