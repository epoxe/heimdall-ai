import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from app import App, advisor_command
from cockpit import startup_greeting, personality_prompt
from flight_log import FlightLog
from session_stats import SessionStats
from watch_report import flying_report, landing_report, orders_report, praise_report, watch_report
from existential import Drift, WATCH_THOUGHTS
from sdk_events import Awareness
import random
from welcome import Welcome


def ship_frame(hull=1, shields=1, loc='Levski'):
    return {
        'game': {'state': 'GAME_STATE_IN_GAME'},
        'actor': {'state': {'location': {'hierarchy': [{'display_name': loc}]}, 'crew_role': 'ACTOR_CREW_ROLE_PILOT'},
                  'vitals': {'health': {'current': 100, 'max': 100}, 'heart_rate': 72}},
        'vehicle': {'state': {'name': 'Cutlass', 'class_name': 'DRAK_Cutlass', 'type': 'VEHICLE_TYPE_SPACESHIP',
                              'health': hull, 'shields': {'level': shields},
                              'flight': {'instruments': {'hydrogen_fuel': .8, 'quantum_fuel': .7, 'g_meter': {'current': 1.1}}}}},
    }


class VikingVoiceTests(unittest.TestCase):
    def test_default_greeting_is_viking(self):
        line = startup_greeting('Viking')
        self.assertTrue(line)
        self.assertNotIn('Ready when you are.', line)

    def test_roast_tone_is_sharp(self):
        self.assertIn('older brother', personality_prompt('Viking'))
        self.assertIn('occasionally profane', personality_prompt('Viking', roast=True))


class WelcomeTests(unittest.TestCase):
    def test_low_shields_are_named_without_inventing_cause(self):
        w = Welcome()
        f = ship_frame(shields=.4)
        w.update(f, 0)
        line = w.update(f, 5, mode='Viking', roast=True)
        self.assertIn('Shields at 40 percent', line)
        self.assertIn('Deal with shields', line)
        self.assertNotIn('because', line)


class ReportTests(unittest.TestCase):
    def test_watch_report_uses_real_readings(self):
        spoken, terminal = watch_report(ship_frame(hull=.62), 'Levski', 'Routine flight', 'Viking')
        self.assertIn('Levski', spoken)
        self.assertIn('Cutlass', spoken)
        self.assertIn('Hull at 62 percent', spoken)
        self.assertIn('Hydrogen fuel at 80 percent', spoken)
        self.assertIn('WATCH REPORT', terminal)
        self.assertNotIn('destroyed', spoken.lower())

    def test_flying_report_refuses_to_grade_unseen_flight(self):
        spoken, _ = flying_report(SessionStats(), [], 'Viking', True)
        self.assertIn('did not see', spoken)

    def test_flying_report_uses_session_and_peaks(self):
        session = SessionStats()
        session.seen_game = True
        session.play_seconds = 120
        session.ships['Cutlass'] = 'Cutlass'
        spoken, terminal = flying_report(session, [6.2, 8.4], 'Viking', True)
        self.assertIn('Distinct ship models flown: 1', spoken)
        self.assertIn('8.4 gees', spoken)
        self.assertIn('yanking the stick', spoken)
        self.assertIn('FLYING REPORT', terminal)


class CommandTests(unittest.TestCase):
    def test_advisor_aliases(self):
        self.assertEqual(advisor_command('Heimdall, watch report'), 'watch report')
        self.assertEqual(advisor_command("how's my flying"), 'flying report')
        self.assertEqual(advisor_command('rate my flying'), 'flying report')
        self.assertEqual(advisor_command("how's my landing"), 'landing report')
        self.assertEqual(advisor_command('what are we doing'), 'orders')
        self.assertEqual(advisor_command('praise me'), 'praise me')

    def test_handle_watch_and_flying(self):
        a = App.__new__(App)
        a.mode = 'Viking'
        a.cfg = {'roast_banter': True}
        a.events = __import__('queue').Queue()
        a.telemetry = Mock()
        a.telemetry.snapshot.return_value = ship_frame()
        a.telemetry.status = 'offline'
        a.telemetry.session = SessionStats()
        a.flight_log = SimpleNamespace(loc='Levski', data={'peaks': []})
        a.autonomy = SimpleNamespace(mode='Routine flight')
        spoken = a.handle('watch report')
        self.assertIn('Levski', spoken)
        self.assertIn('did not see', a.handle('rate my flying'))
        a.telemetry.snapshot.return_value = ship_frame()
        self.assertIn('Landing report', a.handle('landing report'))
        self.assertIn('Orders', a.handle('what are we doing'))
        self.assertIn('did not see', a.handle('praise me'))


class ArrivalTests(unittest.TestCase):
    def test_quantum_arrival_uses_reported_location(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = FlightLog(Path(tmp) / 'flight.json')
            start = {
                'actor': {'state': {'crew_role': 'ACTOR_CREW_ROLE_PILOT', 'location': {'hierarchy': [{'display_name': 'Hurston'}]}}},
                'vehicle': {'state': {'class_name': 'Cutlass', 'type': 'VEHICLE_TYPE_SPACESHIP',
                                      'quantum_travel': {'state': 4, 'destination': {'display_name': 'ArcCorp'}, 'eta_seconds': 20}}},
            }
            first = log.update(start, 1, now=0) or log.update(start, 1, now=2)
            self.assertIn('Quantum transit', first)
            end = {
                'actor': start['actor'],
                'vehicle': {'state': {'class_name': 'Cutlass', 'type': 'VEHICLE_TYPE_SPACESHIP',
                                      'quantum_travel': {'state': 'QUANTUM_TRAVEL_STATE_IDLE'}}},
            }
            line = log.update(end, 1, now=3)
            self.assertIn('Quantum transit complete', line)
            self.assertIn('Hurston', line)


class BanterGateTests(unittest.TestCase):
    def test_ship_color_allowed_with_roast_off(self):
        from dynamic_banter import Cue, Request
        a = App.__new__(App)
        a.mode = 'Viking'
        a.cfg = {'roast_banter': False, 'flight_banter': True, 'mission_commentary': True}
        a.telemetry = SimpleNamespace(connection_generation=1)
        req = Request(Cue('ship', {'ship': 'Cutlass'}), 1, time.monotonic() + 30)
        snap = {'game': {'state': 'GAME_STATE_IN_GAME'}, 'vehicle': {'state': {'name': 'Cutlass', 'class_name': 'Cutlass'}}}
        self.assertTrue(a.banter_valid(req, time.monotonic(), snap))
        a.mode = 'Professional'
        self.assertFalse(a.banter_valid(req, time.monotonic(), snap))


class ExtraReportTests(unittest.TestCase):
    def test_landing_report_does_not_invent_quality(self):
        frame = ship_frame()
        frame['vehicle']['state']['flight']['state'] = {'is_landed': True, 'gear': 'VEHICLE_COMPONENT_DEPLOYMENT_STATE_DEPLOYED'}
        spoken, terminal = landing_report(frame, 'Viking')
        self.assertIn('landed state', spoken)
        self.assertIn('Landing gear reported deployed', spoken)
        self.assertIn('will not invent', spoken)
        self.assertNotIn('ugly', spoken.lower())
        self.assertIn('LANDING REPORT', terminal)

    def test_orders_report_uses_tracked_contract(self):
        frame = ship_frame()
        frame['actor']['state']['tracked_contract'] = {'details': {
            'contract_id': 'a', 'title': 'Cargo haul', 'current_objective': {'text': 'Deliver 2/5 boxes'},
            'objectives_completed': 1, 'objectives_total': 2}}
        spoken, terminal = orders_report(frame, 'Levski', 'Routine flight', 'Viking')
        self.assertIn('Cargo haul', spoken)
        self.assertIn('Deliver 2 of 5 boxes', spoken)
        self.assertIn('Levski', spoken)
        self.assertIn('ORDERS', terminal)

    def test_praise_refuses_unseen_and_needs_a_win(self):
        spoken, _ = praise_report(SessionStats(), 'Viking', True)
        self.assertIn('did not see', spoken)
        session = SessionStats()
        session.seen_game = True
        session.play_seconds = 60
        spoken, _ = praise_report(session, 'Viking', True)
        self.assertIn('finished job', spoken)
        session.completed['Cargo haul'] = 'Cargo haul'
        spoken, _ = praise_report(session, 'Viking', True)
        self.assertIn('adequate', spoken)

    def test_viking_seat_and_watch_thoughts(self):
        a = Awareness()
        frame = {'game': {'state': 'GAME_STATE_IN_GAME'}}
        self.assertEqual(a.update(frame, [{'type': 'GAME_EVENT_TYPE_ACTOR_ENTER_SEAT'}], 1, now=1, mode='Viking'),
                         'In the seat. Try to earn it.')
        drift = Drift(random.Random(2))
        drift.update(0, 1, True, False, True, personality='Viking')
        line = drift.update(800, 1, True, False, True, personality='Viking')
        self.assertIn(line, WATCH_THOUGHTS)
