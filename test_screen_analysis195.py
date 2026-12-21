import unittest
from unittest.mock import Mock, patch

from PIL import Image
from app import App


class ScreenAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.app = App.__new__(App)
        self.app.cfg = {'vision_enabled':False,'web_search':False}
        self.app.db = None
        self.app.plan = Mock()
        self.app.plan.ask.return_value = 'I see the cockpit.'
        self.app.telemetry = Mock()
        self.app.telemetry.snapshot.return_value = {}
        self.app.flight_log = Mock()
        self.app.flight_log.location.return_value = ''
        self.app.history = []
        self.app.mode = 'Professional'

    def test_checkbox_updates_existing_setting(self):
        self.app.vision_var = Mock()
        self.app.vision_var.get.return_value = True
        self.app.volume_save_job = None
        self.app.save_volume = Mock()
        self.app.change_vision()
        self.assertTrue(self.app.cfg['vision_enabled'])
        self.app.save_volume.assert_called_once()

    def test_disabled_request_provides_settings_path(self):
        self.assertIn('Settings, General',self.app.handle('Analyze screen'))
        self.app.plan.ask.assert_not_called()

    def test_explicit_vs_ordinary_question(self):
        self.app.cfg['vision_enabled'] = True
        with patch('app.game_focused',return_value=True), patch('PIL.ImageGrab.grab',return_value=Image.new('RGB',(80,60))) as grab:
            self.app.handle('What am I doing?')
            grab.assert_not_called()
            self.app.handle('Analyze my screen and tell me what I am doing.')
            grab.assert_called_once()
            request=self.app.plan.ask.call_args.args[0]
            self.assertEqual(request['input'][0]['content'][-1]['type'],'input_image')

    def test_no_upload_if_focus_changes(self):
        self.app.cfg['vision_enabled'] = True
        with patch('app.game_focused',side_effect=[True,False]), patch('PIL.ImageGrab.grab',return_value=Image.new('RGB',(80,60))):
            self.assertIn('lost focus',self.app.handle('Analyze screen'))
        self.app.plan.ask.assert_not_called()
