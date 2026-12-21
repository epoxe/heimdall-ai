"""Conservative, read-only recommendations derived from fresh SDK samples."""
from collections import deque
import threading
import time

from flight_log import label, num
from session_stats import ship_flown
from ship_alerts import ratio, readings, shield_faces

TRAVELING = (4, 'QUANTUM_TRAVEL_STATE_TRAVELING')


def falling_rate(samples, minimum_time, minimum_loss):
    if len(samples) < 5 or samples[-1][0] - samples[0][0] < minimum_time:
        return None
    loss = samples[0][1] - samples[-1][1]
    changes = [a[1] - b[1] for a, b in zip(samples, list(samples)[1:])]
    decreases = sum(d > 0 for d in changes)
    if loss < minimum_loss or decreases < 3 or sum(d < 0 for d in changes) > decreases / 3:
        return None
    return loss / (samples[-1][0] - samples[0][0])


class Copilot:
    def __init__(self):
        self.lock = threading.RLock()
        self.series = {}
        self.context = None
        self.latest = None
        self.fight = None
        self.last_fight = None
        self.cooldowns = {}
        self.last_advice = -1e9
        self.descent_since = None

    def sample(self, key, value, now, window=60, reset_on_gain=False):
        if value is None:
            self.series.pop(key, None)
            return ()
        samples = self.series.setdefault(key, deque())
        if samples and (now - samples[-1][0] > 3 or (reset_on_gain and value - samples[-1][1] > .002)):
            samples.clear()
        if not samples or now - samples[-1][0] >= 1:
            samples.append((now, value))
        while samples and now - samples[0][0] > window:
            samples.popleft()
        return samples

    def observe(self, frame, connection, combat, fuel_ready, now=None):
        now = time.monotonic() if now is None else now
        actor = frame.get('actor', {}).get('state', {})
        ship, readings_now = readings(frame)
        flight = ship.get('flight', {})
        instruments = flight.get('instruments', {})
        flight_state = flight.get('state', {})
        power = ship.get('power', {})
        pilot = actor.get('crew_role') in (1, 'ACTOR_CREW_ROLE_PILOT')
        name = label(ship.get('name')) or label(ship.get('class_name'))
        is_ship = ship.get('type') in (1, 'VEHICLE_TYPE_SPACESHIP')
        quantum = ship.get('quantum_travel', {})
        traveling = quantum.get('state') in TRAVELING
        master_mode = ship.get('master_mode', {}).get('mode')
        with self.lock:
            context = (connection, label(actor.get('player_name')), label(ship.get('class_name')), name)
            changed = context != self.context or self.latest is None or now - self.latest['at'] > 3
            if changed or not (pilot and name and is_ship):
                self.series.clear()
                self.descent_since = None
                if self.fight:
                    self.fight['ended'] = 'Telemetry or piloting context changed'
                    self.last_fight, self.fight = self.fight, None
            if self.context and self.context[1] and context[1] and self.context[1] != context[1]:
                self.last_fight = None
            self.context = context
            if not (pilot and name and is_ship):
                self.latest = None
                return
            flying = bool(ship_flown(actor, ship))
            shield = readings_now['Shields'] if power.get('shield_generators') is True and master_mode not in (1, 'VEHICLE_MASTER_MODE_NAVIGATION') and 'NAV' not in str(master_mode) else None
            if not changed and self.latest['mode'] != master_mode:
                self.series.pop('shield', None)
                if self.fight:
                    self.fight['previous'].pop('shield', None)
            hull = readings_now['Hull']
            hydrogen = ratio(instruments.get('hydrogen_fuel')) if fuel_ready else None
            qfuel = ratio(instruments.get('quantum_fuel')) if fuel_ready else None
            altitude = instruments.get('radar_altitude')
            vertical = instruments.get('vertical_speed_indicator')
            clearance = altitude / -vertical if not traveling and flight_state.get('is_landed') is False and num(altitude) and 0 < altitude <= 700 and num(vertical) and vertical < -12 else None
            if clearance is not None and clearance <= 10:
                if self.descent_since is None:
                    self.descent_since = now
            else:
                self.descent_since = None

            speed = instruments.get('speed')
            h_samples = self.sample('hydrogen', hydrogen if flying and not traveling and num(speed) and speed > 5 else None, now, reset_on_gain=True)
            burn = falling_rate(h_samples, 15, .004)
            h_seconds = hydrogen / burn if burn and hydrogen is not None else None
            speed_samples = self.sample('speed', speed if h_samples and num(speed) else None, now)
            h_distance = None
            if h_seconds is not None and len(speed_samples) >= 5:
                speeds = [v for _, v in speed_samples]
                average = sum(speeds) / len(speeds)
                if average > 0 and max(speeds) - min(speeds) <= .25 * average:
                    h_distance = h_seconds * average
            distance = quantum.get('remaining_distance_m')
            destination = label(quantum.get('destination'))
            remaining = distance if traveling and num(distance) and distance >= 0 else None
            if not traveling or not self.latest or self.latest['destination'] != destination or (remaining is not None and self.latest['remaining'] is not None and remaining > self.latest['remaining']):
                self.series.pop('qfuel', None)
                self.series.pop('qdistance', None)
            qs = self.sample('qfuel', qfuel if remaining is not None else None, now, reset_on_gain=True)
            ds = self.sample('qdistance', remaining if qfuel is not None else None, now)
            qburn = falling_rate(qs, 12, .003)
            qspeed = falling_rate(ds, 12, 1000)
            q_range = qfuel * qspeed / qburn if qspeed and qburn else None
            hull_rate = falling_rate(self.sample('hull', hull, now, 20, True), 4, .05)
            shield_rate = falling_rate(self.sample('shield', shield, now, 20, True), 4, .08)
            self.latest = dict(at=now, name=name, mode=master_mode, hull=hull, shield=shield,
                               weakest=min(shield_faces(frame).items(), key=lambda item: item[1], default=None) if shield is not None else None,
                               hydrogen=hydrogen, qfuel=qfuel, endurance=h_seconds, h_distance=h_distance,
                               q_range=q_range, remaining=remaining, destination=destination, clearance=clearance,
                               retreat=bool(combat and ((hull_rate and hull <= .55 and hull / hull_rate <= 35)
                                                   or (shield_rate and shield <= .40 and shield / shield_rate <= 12))),
                               combat=combat)
            self.record_combat(combat, now, name, hull, shield, speed, instruments)

    def record_combat(self, combat, now, name, hull, shield, speed, instruments):
        if not combat:
            if self.fight:
                self.fight['ended'] = 'Threat telemetry cleared'
                self.last_fight, self.fight = self.fight, None
            return
        if self.fight is None:
            self.fight = dict(name=name, start=now, at=now, previous={}, minimum={}, loss={}, speed=None, g=None,
                              ended='Threat window in progress')
        fight = self.fight
        fight['at'] = now
        for key, value in [('hull', hull), ('shield', shield)]:
            previous = fight['previous'].get(key)
            if value is None:
                fight['previous'].pop(key, None)
                continue
            fight['minimum'][key] = min(fight['minimum'].get(key, value), value)
            if previous is not None and previous > value:
                fight['loss'][key] = fight['loss'].get(key, 0) + previous - value
            fight['previous'][key] = value
        if num(speed):
            fight['speed'] = max(speed, fight['speed']) if fight['speed'] is not None else speed
        g = instruments.get('g_meter', {}).get('current')
        if num(g):
            fight['g'] = max(abs(g), fight['g']) if fight['g'] is not None else abs(g)

    def advisory(self, now, ready, medical=False):
        with self.lock:
            s = self.latest
            if not s or not ready or medical or now - self.last_advice < 25:
                return None
            choices = (
                ('terrain', self.descent_since is not None and now - self.descent_since >= 1,
                 'Rapid closure with terrain. Reduce your descent.'),
                ('retreat', s['retreat'], 'Ship protection is dropping rapidly. I recommend breaking contact if you have a clear exit.'),
                ('quantum', s['q_range'] is not None and s['remaining'] > s['q_range'] * 1.25 and not s['combat'],
                 'At the observed consumption rate, we may be short on quantum fuel before arrival. Verify the route.'),
                ('fuel', s['endurance'] is not None and 20 <= s['endurance'] <= 180 and not s['combat'],
                 'Hydrogen fuel is falling steadily. At this burn rate, plan a refuel within approximately %d minutes.' % max(1, round((s['endurance'] or 0) / 60))),
            )
            for key, applies, line in choices:
                if applies and now >= self.cooldowns.get(key, 0):
                    self.cooldowns[key] = now + 120
                    self.last_advice = now
                    return key, line
            return None

    def report(self, kind, now=None):
        now = time.monotonic() if now is None else now
        with self.lock:
            if kind == 'combat debrief':
                result = self.fight or self.last_fight
                if not result:
                    return 'No combat window has been observed from the pilot seat this session.', ''
                lines = [f'{result["name"]} | {result["ended"]} | {result["at"] - result["start"]:.0f} seconds']
                for field, value in result['minimum'].items():
                    lines.append(f'Lowest {field}: {value:.0%}. Observed cumulative drop: {result["loss"].get(field,0)*100:.0f} percentage points.')
                if result['speed'] is not None:
                    lines.append(f'Peak speed: {result["speed"]:.0f} m/s.')
                if result['g'] is not None:
                    lines.append(f'Peak measured load: {result["g"]:.1f} G.')
                lowest = result['minimum'].get('hull')
                summary = f'Lowest observed hull was {lowest:.0%}.' if lowest is not None else 'Hull readings were unavailable.'
                return 'Combat debrief. ' + summary + ' The full report is in the terminal.', 'COMBAT DEBRIEF\n' + '\n'.join(lines)
            s = self.latest
            if not s or now - s['at'] > 3:
                return 'Fresh pilot-seat spacecraft telemetry is unavailable.', ''
            lines = [s['name']]
            for key, label_text in [('hull','Hull'),('shield','Shields'),('hydrogen','Hydrogen fuel'),('qfuel','Quantum fuel')]:
                value = s[key]
                lines.append(f'{label_text}: {value:.0%}' if value is not None else f'{label_text}: unavailable')
            if s['weakest']:
                lines.append(f'Weakest {s["weakest"][0].lower()}: {s["weakest"][1]:.0%}')
            if s['endurance'] is not None:
                lines.append(f'Estimated hydrogen endurance: {s["endurance"]/60:.1f} min at observed burn')
            if s['h_distance'] is not None:
                lines.append(f'Estimated hydrogen distance: {s["h_distance"]/1000:,.0f} km at observed speed and burn')
            if s['q_range'] is not None:
                lines.append(f'Estimated quantum range: {s["q_range"]/1000:,.0f} km at observed burn')
            if s['remaining'] is not None:
                lines.append(f'Quantum distance remaining to {s["destination"] or "destination"}: {s["remaining"]/1000:,.0f} km')
            if kind == 'fuel range':
                spoken = f'Hydrogen may last {s["endurance"]/60:.1f} minutes at the observed burn.' if s['endurance'] is not None else 'I need a longer continuous fuel burn sample to estimate hydrogen endurance.'
                if s['q_range'] is not None:
                    spoken += f' Observed quantum range estimate is {s["q_range"]/1000:,.0f} kilometers.'
                else:
                    spoken += ' A quantum range estimate is unavailable.'
            elif s['retreat']:
                spoken = 'Ship protection is deteriorating. Consider breaking contact if you have a clear exit.'
            else:
                spoken = 'Tactical status is in the terminal.'
            return spoken, 'COPILOT REPORT\n' + '\n'.join(lines)
