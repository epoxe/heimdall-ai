import struct
import unittest

from mic_noise_gate import OFF, METER_FLOOR, NoiseGate, level_db, threshold_value

BLOCK = 800


def pcm(value):
    return struct.pack('<h', value) * BLOCK


class MicNoiseGateTests(unittest.TestCase):
    def setUp(self):
        self.gate = NoiseGate(16000)
        self.silence = pcm(0)
        self.quiet = pcm(60)
        self.voice = pcm(2700)

    def test_meter_and_off(self):
        self.assertEqual(level_db(self.silence), METER_FLOOR)
        self.assertAlmostEqual(level_db(pcm(3277)), -20, places=1)
        self.assertEqual(threshold_value('invalid'), OFF)
        self.assertEqual(threshold_value(12), -20)
        self.assertEqual(self.gate.process(self.quiet, OFF), self.quiet)

    def test_quiet_noise_becomes_silence_and_onset_is_preserved(self):
        for _ in range(10):
            self.assertEqual(self.gate.process(self.quiet, -42), self.silence)
        self.assertEqual(self.gate.process(self.voice, -42), self.quiet * 3 + self.voice)
        self.assertTrue(self.gate.open)

    def test_hold_and_hysteresis_between_syllables(self):
        self.gate.process(self.voice, -42)
        for _ in range(2):
            self.assertEqual(self.gate.process(self.quiet, -42), self.quiet)
        softer_voice = pcm(230)
        self.assertLess(level_db(softer_voice), -42)
        self.assertEqual(self.gate.process(softer_voice, -42), softer_voice)
        for _ in range(5):
            self.assertEqual(self.gate.process(self.quiet, -42), self.quiet)
        self.assertEqual(self.gate.process(self.quiet, -42), self.silence)
        self.assertFalse(self.gate.open)

    def test_setting_change_and_capture_reset_drop_buffer(self):
        self.gate.process(self.quiet, -42)
        self.assertEqual(self.gate.process(self.voice, -38), self.voice)
        self.gate.process(self.quiet, -38)
        self.gate.reset()
        self.assertEqual(self.gate.process(self.voice, -38), self.voice)
