import unittest
from sdk_events import Awareness

class BoardingGreeting(unittest.TestCase):
    def test_seat_entry_greeting(self):
        a=Awareness()
        frame={'game':{'state':'GAME_STATE_IN_GAME'}}
        self.assertEqual(a.update(frame,[{'type':'GAME_EVENT_TYPE_ACTOR_ENTER_SEAT'}],1,now=10),
                         'Welcome aboard, Captain!')
        self.assertIsNone(a.update(frame,[],1,now=11))
    def test_queued_greeting_and_seat_exit(self):
        a=Awareness()
        frame={'game':{'state':'GAME_STATE_IN_GAME'}}
        self.assertIsNone(a.update(frame,[{'type':'GAME_EVENT_TYPE_ACTOR_ENTER_SEAT'}],1,ready=False,now=10))
        self.assertEqual(a.update(frame,[],1,now=11),'Welcome aboard, Captain!')
        self.assertEqual(a.update(frame,[{'type':'GAME_EVENT_TYPE_ACTOR_LEAVE_SEAT'}],1,now=12).kind,'seat_exit')
