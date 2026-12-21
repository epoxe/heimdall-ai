import queue
import threading
import unittest
from unittest.mock import MagicMock, Mock, patch

from app import App
from voice_activation import OPEN_MIC, OpenMicGate, open_mic_command


class OpenMicTests(unittest.TestCase):
    def make_app(self):
        app = App.__new__(App)
        app.cfg = {}
        app.voice_mode = OPEN_MIC
        app.mic_error = None
        app.wake_pending = False
        app.jobs, app.events = queue.Queue(), queue.Queue()
        app.busy, app.stop, app.muted = threading.Event(), threading.Event(), threading.Event()
        return app

    def test_settle_after_playback(self):
        gate = OpenMicGate()
        gate.hold(10)
        self.assertFalse(gate.ready(10.4))
        gate.hold(10.4)
        self.assertFalse(gate.ready(10.8))
        self.assertTrue(gate.ready(10.9))

    def test_finalized_transcript_and_mute(self):
        self.assertIsNone(open_mic_command('[unk] <unk>'))
        self.assertEqual(open_mic_command('  What   is my fuel level '), 'What is my fuel level')
        app = self.make_app()
        self.assertFalse(app.queue_question('mute microphone', open_mic=True))
        self.assertTrue(app.muted.is_set())
        self.assertTrue(app.jobs.empty())

    def test_listener_submits_without_a_wake_word_or_key(self):
        app = self.make_app()
        recognizer = Mock()
        recognizer.AcceptWaveform.side_effect = [False, True]
        recognizer.PartialResult.return_value = '{"partial":"fuel"}'
        recognizer.Result.return_value = '{"text":"fuel range"}'
        vosk = Mock()
        vosk.KaldiRecognizer.return_value = recognizer
        audio_input = MagicMock()
        audio_input.query_devices.return_value = {'name':'Test microphone'}
        chunks = Mock()
        chunks.get.side_effect = [bytes(400), bytes(400)]
        submit = app.queue_question

        def accepted(text, **kwargs):
            result = submit(text, **kwargs)
            app.stop.set()
            return result

        with patch.dict('sys.modules', {'vosk':vosk,'sounddevice':audio_input}), \
             patch('app.MODEL') as model, patch('app.queue.Queue', return_value=chunks), \
             patch('app.OpenMicGate.ready', return_value=True), patch.object(app,'queue_question',side_effect=accepted):
            model.exists.return_value=True
            app.listen()

        self.assertIsNone(app.mic_error)
        self.assertEqual(app.jobs.get_nowait(), ('ask_open_mic','fuel range'))
        self.assertFalse(app.ptt_active)
        self.assertFalse(app.wake_pending)
        self.assertFalse(app.recording)
        self.assertIn(('status','Open Mic — listening'), list(app.events.queue))
