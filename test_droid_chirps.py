import unittest, random,struct
from droid_chirps import synthesize_chirp,synthesize_sound,SOUNDS,RETIRED_CUES,play_chirp
class ChirpTests(unittest.TestCase):
    def test_retired_cues_silent(self):
        for name in RETIRED_CUES:
            self.assertEqual(synthesize_sound(name),b'')
        self.assertEqual(synthesize_chirp(),b'')
    def test_retired_cues_never_open_audio_device(self):
        from unittest.mock import MagicMock,patch
        device=MagicMock()
        with patch.dict('sys.modules',{'sounddevice':device}):
            for name in RETIRED_CUES:play_chirp(1,kind=name)
            play_chirp(1)
        self.assertEqual(device.mock_calls,[])
    def test_only_selected_previews(self):
        self.assertEqual(set(SOUNDS),{'received','laugh'})
    def test_pcm_bounds_and_duration(self):
        for name in SOUNDS:
            for seed in range(4):
                raw=synthesize_sound(name,16000,1,random.Random(seed))
                samples=struct.unpack('<%dh'%(len(raw)//2),raw)
                self.assertGreater(len(samples),1600)
                self.assertLess(len(samples),48000 if name=="laugh" else 16000)
                self.assertLessEqual(max(abs(s) for s in samples),16500 if name in ("laugh","received") else 7209)
                self.assertTrue(any(samples))
                self.assertEqual(samples[0],0);self.assertEqual(samples[-1],0)
    def test_muted(self):
        for name in (*SOUNDS,'idle'):
            self.assertFalse(any(synthesize_sound(name,16000,0,random.Random(1))))
    def test_acknowledgment_exact_selected_clip(self):
        outputs=[synthesize_sound('received',16000,1,random.Random(i)) for i in range(10)]
        self.assertTrue(all(.66 < len(x)/32000 < .68 for x in outputs))
        self.assertEqual(len(set(outputs)),1)
    def test_acknowledgment_muted(self):
        self.assertFalse(any(synthesize_chirp(16000,0,random.Random(1),acknowledgment=True)))
    def test_distinct_sounds(self):
        self.assertEqual(len({synthesize_sound(name,16000,1,random.Random(2)) for name in SOUNDS}),len(SOUNDS))
    def test_abort_during_priority_warning(self):
        from unittest.mock import Mock,MagicMock,patch
        from types import SimpleNamespace
        device=MagicMock();stream=device.RawOutputStream.return_value.__enter__.return_value
        device.query_devices.return_value={'default_samplerate':16000}
        stop=Mock(side_effect=[False,False,True])
        with patch.dict('sys.modules',{'sounddevice':device}):
            play_chirp(1,kind='received',stop=stop)
        stream.write.assert_called_once()
        stream.abort.assert_called_once()
