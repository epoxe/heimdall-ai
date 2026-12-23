import unittest

from cockpit_talk import CockpitTalk, TALK_KINDS, detect, local_line
from dynamic_banter import GUIDANCE, context


def base():
    return {
        'header': {'game_time_unix_ms': 1_000_000},
        'game': {'state': 'GAME_STATE_IN_GAME'},
        'actor': {
            'state': {
                'locomotion': 'ACTOR_LOCOMOTION_STATE_SEATED',
                'crew_role': 'ACTOR_CREW_ROLE_PILOT',
                'crime_stat': 0,
                'location': {'armistice_zone': False},
            },
            'vitals': {'oxygen': {'current': 100, 'max': 100}},
            'environment': {'breathable_atmosphere': True},
        },
        'vehicle': {'state': {
            'name': 'Cutlass',
            'type': 'VEHICLE_TYPE_SPACESHIP',
            'lights_enabled': False,
            'doors': {'open_state': 'DOOR_OPEN_STATE_CLOSED'},
            'power': {'weapons': False},
            'master_mode': {'mode': 'VEHICLE_MASTER_MODE_NAVIGATION'},
            'quantum_travel': {'state': 'QUANTUM_TRAVEL_STATE_IDLE'},
            'flight': {
                'state': {'is_landed': False},
                'instruments': {
                    'speed': 120,
                    'hydrogen_fuel': 0.8,
                    'quantum_fuel': 0.7,
                    'boost': {'reserves': 0.9},
                },
            },
        }},
        'weapons': {'countermeasures': [{'type': 'COUNTERMEASURE_TYPE_DECOY', 'amount': 8}]},
    }


class DetectTests(unittest.TestCase):
    def test_quiet_ship_has_no_talk(self):
        self.assertEqual(detect(base()), {})

    def test_each_scenario_needs_its_reading(self):
        cases = {
            'thin_air': lambda f: (
                f['actor']['state'].update(locomotion='ACTOR_LOCOMOTION_STATE_EVA'),
                f['actor']['environment'].update(breathable_atmosphere=False),
                f['actor']['vitals'].update(oxygen={'current': 40, 'max': 100}),
            ),
            'open_door': lambda f: f['vehicle']['state']['doors'].update(open_state='DOOR_OPEN_STATE_OPENED'),
            'hydrogen_thin': lambda f: f['vehicle']['state']['flight']['instruments'].update(hydrogen_fuel=0.22),
            'quantum_thin': lambda f: (
                f['vehicle']['state']['flight']['instruments'].update(quantum_fuel=0.18),
                f['vehicle']['state']['quantum_travel'].update(state='QUANTUM_TRAVEL_STATE_TRAVELING', destination={'display_name': 'ArcCorp'}),
            ),
            'boost_spent': lambda f: f['vehicle']['state']['flight']['instruments']['boost'].update(reserves=0.1),
            'empty_decoys': lambda f: f['weapons'].update(countermeasures=[{'type': 'COUNTERMEASURE_TYPE_DECOY', 'amount': 0}]),
            'stealth_lights': lambda f: (
                f['vehicle']['state']['master_mode'].update(mode='VEHICLE_MASTER_MODE_STEALTH'),
                f['vehicle']['state'].update(lights_enabled=True),
            ),
            'armistice_heat': lambda f: (
                f['actor']['state']['location'].update(armistice_zone=True),
                f['vehicle']['state']['master_mode'].update(mode='VEHICLE_MASTER_MODE_SCM'),
            ),
            'contract_clock': lambda f: f['actor']['state'].update(tracked_contract={'details': {
                'title': 'Cargo haul', 'ends_at_unix_ms': 1_000_000 + 480_000,
                'objectives_completed': 1, 'objectives_total': 3,
            }}),
            'wanted': lambda f: f['actor']['state'].update(crime_stat=2),
        }
        self.assertEqual(set(cases), set(TALK_KINDS))
        for kind, mutate in cases.items():
            frame = base()
            mutate(frame)
            found = detect(frame)
            self.assertIn(kind, found, kind)
            line = local_line(kind, found[kind], 'Viking', True)
            self.assertTrue(line)
            self.assertIn(kind, GUIDANCE)

    def test_missing_fields_do_not_invent_a_scenario(self):
        frame = base()
        frame['vehicle']['state']['flight']['instruments'].pop('hydrogen_fuel')
        frame['actor'].pop('environment')
        frame['weapons']['countermeasures'][0].pop('amount')
        found = detect(frame)
        self.assertNotIn('hydrogen_thin', found)
        self.assertNotIn('thin_air', found)
        self.assertNotIn('empty_decoys', found)

    def test_roast_off_states_the_fact_without_the_jab(self):
        line = local_line('hydrogen_thin', {'hydrogen_percent': 22}, 'Viking', False)
        self.assertIn('22 percent', line)
        self.assertNotIn('clock', line)
        self.assertIn('Plan the next stop', line)

    def test_roast_on_jab_uses_the_reading(self):
        line = local_line('hydrogen_thin', {'hydrogen_percent': 22}, 'Viking', True)
        self.assertIn('22 percent', line)
        self.assertIn('tank', line)
        self.assertNotIn('dare', line)

    def test_thin_air_stays_serious_even_with_roast(self):
        line = local_line('thin_air', {'locomotion': 'eva', 'oxygen_percent': 40}, 'Viking', True)
        self.assertIn('EVA', line)
        self.assertIn('40 percent', line)
        self.assertNotIn('waste', line)
        self.assertNotIn('suit is doing', line)


class ClockTests(unittest.TestCase):
    def test_stable_reading_fires_once(self):
        talk = CockpitTalk()
        frame = base()
        frame['actor']['state']['crime_stat'] = 3
        self.assertIsNone(talk.update(frame, 1, now=0))
        self.assertIsNone(talk.update(frame, 1, now=1))
        cue = talk.update(frame, 1, now=3)
        self.assertEqual(cue.kind, 'wanted')
        self.assertEqual(cue.facts['crime_stat'], 3)
        self.assertIsNone(talk.update(frame, 1, now=4))

    def test_context_keeps_private_wallet_out(self):
        frame = base()
        frame['actor']['state']['uec_balance'] = 5000
        frame['actor']['state']['player_name'] = 'private player'
        facts = context(frame, 'Levski', 'Routine flight')
        self.assertEqual(facts['hydrogen_percent'], 80)
        self.assertNotIn('uec_balance', facts)
        self.assertNotIn('private player', str(facts))
