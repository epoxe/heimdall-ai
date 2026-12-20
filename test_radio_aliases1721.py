import queue,threading,unittest
from unittest.mock import Mock,patch
from types import SimpleNamespace
from app import App
from hcn_radio import parse_radio,Radio,STATIONS
from test_hcn_radio1719 import FakePlayer,until

class ChannelAliases(unittest.TestCase):
    def test_aliases(self):
        for phrase in ('next channel','next radio channel','change channel','switch channel','skip channel','change the radio station','Heimdall, could you go to the next channel please?','next station'):
            self.assertEqual(parse_radio(phrase),'next',phrase)
        for phrase in ('previous channel','last channel','go back a channel','previous radio station'):
            self.assertEqual(parse_radio(phrase),'previous',phrase)
        for phrase in ('don’t change channel','how do I change channel','change channel after landing','radio frequency 305.5','deploy landing gear'):
            self.assertIsNone(parse_radio(phrase),phrase)
    def test_channel_switch_uses_radio_worker(self):
        player=FakePlayer()
        radio=Radio(backend=lambda:player)
        try:
            radio.command(parse_radio('play radio'))
            self.assertTrue(until(lambda:player.urls==[STATIONS[0][2]]))
            radio.command(parse_radio('next channel'))
            self.assertTrue(until(lambda:player.urls[-1]==STATIONS[1][2]))
            radio.command(parse_radio('previous channel'))
            self.assertTrue(until(lambda:player.urls[-1]==STATIONS[0][2]))
        finally:radio.close()
    def test_typed_and_voice_routes_bypass_game_and_ai(self):
        for job_kind in ('ask','ask_logged'):
            with self.subTest(job_kind=job_kind):
                a=App.__new__(App)
                a.cfg={'voice_index':0,'rate':175,'voice_engine':'windows','bindings':{}}
                a.events=queue.Queue();a.jobs=Mock()
                a.stop=threading.Event();a.busy=threading.Event()
                a.ready_status=Mock(return_value='Ready');a.armed=False
                a.handle=Mock(side_effect=AssertionError('AI called'))
                a.radio=Mock();a.radio.status='TUNING Radio Two'
                a.radio.command.side_effect=lambda action:a.stop.set()
                a.command_chirps=False
                a.jobs.get.return_value=(job_kind,'next channel')
                engine=Mock();engine.getProperty.return_value=[SimpleNamespace(id='voice')]
                with patch.dict('sys.modules',{'pyttsx3':SimpleNamespace(init=lambda:engine)}),patch('app.Plan'),patch('app.match_intent') as match,patch('app.game_focused') as focused:
                    a.worker()
                a.radio.command.assert_called_once_with('next')
                a.handle.assert_not_called();match.assert_not_called();focused.assert_not_called()
                engine.say.assert_not_called()
                logs=[]
                while not a.events.empty():logs.append(a.events.get())
                self.assertIn(('log','HCN // TUNING Radio Two'),logs)
