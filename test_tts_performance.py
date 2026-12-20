import unittest, threading
from unittest.mock import Mock
from tts_performance import chunks, PROFILES, SynthesisService
from voice_engines import RemoteVoice
class PerformanceTests(unittest.TestCase):
    def test_profiles(self):self.assertEqual(list(PROFILES.values()),[2,4,0])
    def test_chunks(self):self.assertEqual(chunks('Systems ready. Proceed, Captain!'),['Systems ready. Proceed, Captain!'])
    def test_chunks_long(self):
        text=' '.join(['A long response with punctuation.']*40)
        parts=chunks(text)
        self.assertGreater(len(parts),1)
        self.assertTrue(all(len(x)<=240 for x in parts))
        self.assertEqual(' '.join(parts),text)
    def test_chunks_long_sentence(self):
        text=' '.join(['word']*200)+'.'
        parts=chunks(text)
        self.assertEqual(' '.join(parts),text)
        self.assertTrue(all(len(x)<=240 for x in parts))
    def test_cancel_before_spawn(self):
        s=SynthesisService('.');stop=threading.Event();stop.set()
        self.assertEqual(s.synthesize('kokoro',{},'test',1,stop=stop),(b'',24000));self.assertIsNone(s.proc)
    def test_remote(self):
        s=Mock();s.synthesize.return_value=(b'xx',24000)
        v=RemoteVoice(s,'kokoro',{});self.assertEqual(v.synthesize('test',1),(b'xx',24000))
        s.synthesize.assert_called_once_with('kokoro',{},'test',1,stop=None)
