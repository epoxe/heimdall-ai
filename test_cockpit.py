import unittest, struct
from cockpit import pcm_bars, animated_bars, personality_prompt
class CockpitTests(unittest.TestCase):
    def test_silence(self): self.assertEqual(pcm_bars(bytes(3200)),[0.0]*48)
    def test_signal(self): self.assertEqual(pcm_bars(struct.pack('<h', 17000)*1600),[1.0]*48)
    def test_animation(self): self.assertNotEqual(animated_bars(0),animated_bars(1))
    def test_personality(self): self.assertIn('Avoid jokes',personality_prompt('Professional'))

    def test_viking_is_default_and_help_first(self):
        from cockpit import DEFAULT_PERSONALITY, PERSONALITIES, personality_prompt
        self.assertEqual(DEFAULT_PERSONALITY,'Viking')
        self.assertEqual(next(iter(PERSONALITIES)),'Viking')
        prompt=personality_prompt('Viking')
        self.assertIn('brash space-viking',prompt)
        self.assertIn('useful answer first',prompt)
        self.assertNotIn('world-weary',prompt)
        self.assertIn('Do not roast the Captain',prompt)
        roast=personality_prompt('Viking',roast=True)
        self.assertIn('sharp, cocky, blunt',roast)
        self.assertNotIn('gentle and dry',roast)
    def test_copilot_remains_help_first(self):
        prompt=personality_prompt('Copilot')
        self.assertIn('helpful copilot',prompt)
        self.assertIn('useful answer first',prompt)
        self.assertIn('Do not roast the Captain',prompt)
    def test_optional_sarcasm_stays_help_first(self):
        self.assertIn('Help first',personality_prompt('Maximum sarcasm'))
        self.assertIn('world-weary',personality_prompt('Maximum sarcasm'))
        self.assertIn('useful answer first',personality_prompt('Maximum sarcasm'))
    def test_professional_greeting(self):
        from cockpit import startup_greeting,test_voice_line,situational_quip
        self.assertEqual(startup_greeting('Professional'),'Systems online. Ready for instructions.')
        self.assertEqual(test_voice_line('Professional'),'HEIMDALL online. Voice systems operational.')
        self.assertEqual(situational_quip('Professional','timer'),'')
        self.assertEqual(situational_quip('Copilot','timer'),'')
        self.assertTrue(situational_quip('Viking','timer'))
        self.assertTrue(situational_quip('Maximum sarcasm','timer'))
