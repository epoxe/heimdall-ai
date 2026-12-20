import unittest
from app import App
from speech_text import speech_text
class IdentityTests(unittest.TestCase):
    def test_identity(self):
        response=App.__new__(App).handle('What does Heimdall stand for?')
        self.assertIn('Norse guardian of the Bifrost',response)
        self.assertIn('NorseLine fleet intelligence',speech_text(response))
