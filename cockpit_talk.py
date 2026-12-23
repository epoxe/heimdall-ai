"""Telemetry-grounded cockpit conversation. Facts first; no invented mistakes."""
import math

from dynamic_banter import Cue
from ship_alerts import ratio

TALK_KINDS = (
    'thin_air', 'open_door', 'hydrogen_thin', 'quantum_thin', 'boost_spent',
    'empty_decoys', 'stealth_lights', 'armistice_heat', 'contract_clock', 'wanted',
)
STABLE = 2.5
COOLDOWN = 600.
GAP = 75.


def _num(value):
    return type(value) in (int, float) and math.isfinite(value)


def _state(frame):
    return (frame or {}).get('vehicle', {}).get('state', {}) or {}


def _actor(frame):
    return (frame or {}).get('actor', {}) or {}


def _flight(frame):
    return _state(frame).get('flight', {}) or {}


def _instruments(frame):
    return _flight(frame).get('instruments', {}) or {}


def _landed(frame):
    value = (_flight(frame).get('state', {}) or {}).get('is_landed')
    return value if type(value) is bool else None


def _flying(frame):
    landed = _landed(frame)
    speed = _instruments(frame).get('speed')
    return landed is False or (landed is None and _num(speed) and speed > 1)


def _percent(value):
    amount = ratio(value)
    return None if amount is None else round(amount * 100)


def detect(frame):
    """Return currently true talk scenarios from reported fields only."""
    found = {}
    actor = _actor(frame)
    state = actor.get('state', {}) or {}
    vitals = actor.get('vitals', {}) or {}
    environment = actor.get('environment', {}) or {}
    ship = _state(frame)
    instruments = _instruments(frame)
    flying = _flying(frame)
    landed = _landed(frame)

    locomotion = state.get('locomotion')
    oxygen = vitals.get('oxygen') if isinstance(vitals.get('oxygen'), dict) else {}
    oxygen_pct = None
    if _num(oxygen.get('current')) and _num(oxygen.get('max')) and oxygen['max'] > 0:
        oxygen_pct = round(100 * oxygen['current'] / oxygen['max'])
    if environment.get('breathable_atmosphere') is False and locomotion in (1, 2, 'ACTOR_LOCOMOTION_STATE_ON_FOOT', 'ACTOR_LOCOMOTION_STATE_EVA'):
        facts = {'breathable_atmosphere': False, 'locomotion': str(locomotion).replace('ACTOR_LOCOMOTION_STATE_', '').lower()}
        if oxygen_pct is not None:
            facts['oxygen_percent'] = oxygen_pct
        found['thin_air'] = facts

    door = (ship.get('doors') or {}).get('open_state')
    if flying and door in (1, 'DOOR_OPEN_STATE_OPENED'):
        found['open_door'] = {'door': 'open', 'flying': True}

    hydrogen = _percent(instruments.get('hydrogen_fuel'))
    if flying and hydrogen is not None and hydrogen <= 30:
        found['hydrogen_thin'] = {'hydrogen_percent': hydrogen}

    quantum_fuel = _percent(instruments.get('quantum_fuel'))
    quantum = ship.get('quantum_travel', {}) or {}
    quantum_state = quantum.get('state')
    if quantum_fuel is not None and quantum_fuel <= 25 and quantum_state in (3, 4, 'QUANTUM_TRAVEL_STATE_ALIGNING', 'QUANTUM_TRAVEL_STATE_TRAVELING'):
        facts = {'quantum_fuel_percent': quantum_fuel, 'quantum_state': str(quantum_state).replace('QUANTUM_TRAVEL_STATE_', '').lower()}
        dest = (quantum.get('destination') or {}).get('display_name') if isinstance(quantum.get('destination'), dict) else None
        if dest:
            facts['destination'] = str(dest)[:80]
        found['quantum_thin'] = facts

    boost = _percent((instruments.get('boost') or {}).get('reserves'))
    if flying and boost is not None and boost <= 20:
        found['boost_spent'] = {'boost_percent': boost}

    for pod in ((frame or {}).get('weapons', {}) or {}).get('countermeasures') or []:
        if pod.get('type') in (1, 'COUNTERMEASURE_TYPE_DECOY') and pod.get('amount') == 0:
            found['empty_decoys'] = {'decoy_count': 0}
            break

    mode = (ship.get('master_mode') or {}).get('mode')
    if mode in (3, 'VEHICLE_MASTER_MODE_STEALTH') and ship.get('lights_enabled') is True:
        found['stealth_lights'] = {'master_mode': 'stealth', 'lights_enabled': True}

    location = state.get('location', {}) or {}
    weapons_on = (ship.get('power') or {}).get('weapons')
    if location.get('armistice_zone') is True and (mode in (2, 'VEHICLE_MASTER_MODE_SCM') or weapons_on is True):
        facts = {'armistice_zone': True}
        if mode in (2, 'VEHICLE_MASTER_MODE_SCM'):
            facts['master_mode'] = 'scm'
        if weapons_on is True:
            facts['weapons_powered'] = True
        found['armistice_heat'] = facts

    details = ((state.get('tracked_contract') or {}) if isinstance(state.get('tracked_contract'), dict) else {}).get('details')
    clock = ((frame or {}).get('header', {}) or {}).get('game_time_unix_ms')
    if isinstance(details, dict) and clock is not None and details.get('ends_at_unix_ms') is not None:
        try:
            remaining = (int(details['ends_at_unix_ms']) - int(clock)) / 1000
        except (TypeError, ValueError):
            remaining = None
        done, total = details.get('objectives_completed'), details.get('objectives_total')
        incomplete = not (type(done) is int and type(total) is int and total > 0 and done >= total)
        if remaining is not None and 300 < remaining <= 900 and incomplete:
            facts = {'seconds_remaining': int(remaining)}
            if details.get('title'):
                facts['mission_title'] = str(details['title'])[:80]
            if type(done) is int and type(total) is int and total > 0:
                facts['visible_objectives_completed'] = done
                facts['visible_objectives_total'] = total
            found['contract_clock'] = facts

    crime = state.get('crime_stat')
    if type(crime) is int and crime >= 1:
        found['wanted'] = {'crime_stat': crime}

    return found


def local_line(kind, facts, personality='Viking', roast=False):
    facts = facts or {}
    viking = personality == 'Viking'
    jab = viking and roast
    if kind == 'thin_air':
        where = 'in EVA' if facts.get('locomotion') == 'eva' else 'on foot'
        line = 'You are ' + where + ', and the air is not breathable'
        if facts.get('oxygen_percent') is not None:
            line += '. Suit oxygen is at ' + str(facts['oxygen_percent']) + ' percent'
        return line + '.'
    if kind == 'open_door':
        line = 'A ship door is open, and the ship is not landed.'
        return line + (' Close it before that door becomes the problem.' if jab else '')
    if kind == 'hydrogen_thin':
        line = 'Hydrogen is at ' + str(facts.get('hydrogen_percent')) + ' percent.'
        if jab:
            return line + ' That tank is the clock now. Plan the stop.'
        return line + (' Plan the next stop.' if viking else '')
    if kind == 'quantum_thin':
        line = 'Quantum fuel is at ' + str(facts.get('quantum_fuel_percent')) + ' percent'
        if facts.get('destination'):
            line += ' on the jump toward ' + facts['destination']
        line += '.'
        if jab:
            return line + ' Do not start the next jump on what is left in that tank.'
        return line
    if kind == 'boost_spent':
        line = 'Boost reserves are at ' + str(facts.get('boost_percent')) + ' percent.'
        return line + (' You spent the boost. Fly what the ship still has.' if jab else '')
    if kind == 'empty_decoys':
        line = 'Decoy countermeasures are at zero.'
        return line + (' If a missile locks us, that rack has nothing left to throw.' if jab else '')
    if kind == 'stealth_lights':
        line = 'Stealth mode is selected, and the ship lights are on.'
        return line + (' Stealth with the lights on is not stealth. Pick one.' if jab else '')
    if kind == 'armistice_heat':
        bits = []
        if facts.get('master_mode') == 'scm':
            bits.append('SCM master mode')
        if facts.get('weapons_powered'):
            bits.append('weapons powered')
        detail = ' and '.join(bits) if bits else 'combat systems'
        line = 'We are in an armistice zone with ' + detail + '.'
        if jab:
            return line + ' Stow the fight. This zone is not the place for it.'
        return line + ('' if viking else ' Local restrictions apply.')
    if kind == 'contract_clock':
        minutes = max(1, round(facts.get('seconds_remaining', 0) / 60))
        line = facts['mission_title'] if facts.get('mission_title') else 'The tracked contract'
        line += ' has about ' + str(minutes) + ' minutes left'
        if facts.get('visible_objectives_total'):
            line += ', with ' + str(facts.get('visible_objectives_completed', 0)) + ' of ' + str(facts['visible_objectives_total']) + ' visible objectives done'
        line += '.'
        return line + (' The unfinished objectives are the work. The clock will not wait on them.' if jab else '')
    if kind == 'wanted':
        line = 'CrimeStat is ' + str(facts.get('crime_stat')) + '.'
        return line + (' That number is live. Fly like the system can see it.' if jab else '')
    return None


class CockpitTalk:
    def __init__(self):
        self.connection = None
        self.since = {}
        self.spoken = {}
        self.next_at = 0.

    def update(self, frame, connection, ready=True, now=None):
        now = 0. if now is None else now
        if connection != self.connection:
            self.connection = connection
            self.since.clear()
            self.spoken.clear()
            self.next_at = 0.
        if not frame:
            self.since.clear()
            return None
        active = detect(frame)
        for kind in list(self.since):
            if kind not in active:
                self.since.pop(kind, None)
        for kind, facts in active.items():
            self.since.setdefault(kind, now)
        if not ready or now < self.next_at:
            return None
        for kind in TALK_KINDS:
            if kind not in active:
                continue
            if now - self.since[kind] < STABLE:
                continue
            if now - self.spoken.get(kind, -1e9) < COOLDOWN:
                continue
            self.spoken[kind] = now
            self.next_at = now + GAP
            return Cue(kind, dict(active[kind]))
        return None
