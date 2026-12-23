"""Persistent, per-pilot relationship history built from observed gameplay."""
import json
from pathlib import Path
import threading
import time

from flight_log import label, num
from session_stats import balance_value, ship_flown
from roasts import active_game


class CrewHistory:
    def __init__(self, path):
        self.path = Path(path)
        self.lock = threading.RLock()
        self.pilots = {}
        self.error = None
        try:
            saved = json.loads(self.path.read_text(encoding='utf-8'))
            if saved.get('version') != 1 or not isinstance(saved.get('pilots'), dict):
                raise ValueError('Unknown relationship history format')
            self.pilots = saved['pilots']
            for profile in self.pilots.values():
                if (not isinstance(profile, dict) or not num(profile.get('seconds'))
                        or not isinstance(profile.get('ships'), dict) or not isinstance(profile.get('events'), list)
                        or not isinstance(profile.get('missions'), dict) or not num(profile.get('last_callback'))):
                    raise ValueError('Invalid pilot history')
        except FileNotFoundError:
            pass
        except (OSError, ValueError, AttributeError):
            self.pilots = {}
            self.error = 'Relationship history could not be loaded. The original file was kept.'
        self.previous = None
        self.pilot = None
        self.ship = None
        self.pending = None
        self.next_callback = 0
        self.last_save = -1e9
        self.dirty = False

    def save(self):
        with self.lock:
            if not self.dirty or self.error and 'loaded' in self.error:
                return
            try:
                tmp = self.path.with_suffix('.tmp')
                tmp.write_text(json.dumps({'version': 1, 'pilots': self.pilots}, ensure_ascii=False), encoding='utf-8')
                tmp.replace(self.path)
                self.dirty = False
                self.error = None
            except OSError:
                self.error = 'Relationship history could not be saved.'

    def observe(self, frame, connection, events, missions, now=None, wall=None):
        now = time.monotonic() if now is None else now
        wall = time.time() if wall is None else wall
        actor = frame.get('actor', {}).get('state', {})
        vehicle = frame.get('vehicle', {}).get('state', {})
        pilot = label(actor.get('player_name')) if active_game(frame) else None
        with self.lock:
            old = self.previous
            consecutive = old is not None and old['connection'] == connection and 0 <= now - old['at'] <= 3
            if not pilot:
                # Death can remove the actor snapshot in the same packet.
                if consecutive and any(e.get('type') in (2, 'GAME_EVENT_TYPE_ACTOR_DEAD') for e in events):
                    pilot = old['pilot']
                else:
                    self.previous = self.pilot = self.ship = self.pending = None
                    return
            consecutive = consecutive and old['pilot'] == pilot
            self.pilot = pilot
            profile = self.pilots.setdefault(pilot, {'seconds': 0, 'ships': {}, 'events': [], 'missions': {}, 'last_callback': 0})
            callbacks = profile.setdefault('remembered', {})
            flown = ship_flown(actor, vehicle)
            aboard = label(vehicle.get('name')) or label(vehicle.get('class_name'))
            key = label(vehicle.get('class_name')) or aboard
            self.ship = key
            hull = vehicle.get('health')
            balance = balance_value(actor.get('uec_balance'))
            same_ship = consecutive and key is not None and old['ship'] == key and old['aboard'] == aboard

            def record(kind, detail, record_ship=key):
                profile['events'].append({'kind': kind, 'detail': detail, 'ship': record_ship, 'at': wall})
                del profile['events'][:-250]
                self.dirty = True

            if consecutive and now > old['at']:
                dt = now - old['at']
                profile['seconds'] += dt
                self.dirty = True
                if same_ship and flown and old['flying']:
                    ship = profile['ships'].setdefault(key, {'name': aboard, 'seconds': 0, 'high_g': 0})
                    ship['seconds'] += dt
                    g = vehicle.get('flight', {}).get('instruments', {}).get('g_meter', {}).get('current')
                    if num(g) and abs(g) >= 9 and not old['high_g']:
                        ship['high_g'] += 1
                        if ship['high_g'] in (3, 6, 12):
                            record('High-G pattern', f'High-G loading was observed on {ship["high_g"]} occasions aboard {aboard}.')
                    high_g = abs(g) >= (8 if old['high_g'] else 9) if num(g) else old['high_g']
                else:
                    high_g = False
            else:
                high_g = False

            died = any(e.get('type') in (2, 'GAME_EVENT_TYPE_ACTOR_DEAD') for e in events)
            respawned = any(e.get('type') in (1, 5, 'GAME_EVENT_TYPE_ACTOR_RESPAWN', 'GAME_EVENT_TYPE_ACTOR_SPAWN') for e in events)
            dead = bool(consecutive and old['dead'] and not respawned)
            if died and not dead:
                record('Pilot death', 'The telemetry reported a pilot death.', key or (old['ship'] if consecutive else None))
                dead = True
            if same_ship and num(hull) and hull == 0 and num(old['hull']) and 0 < old['hull'] <= 1:
                record('Hull loss', 'The hull reading fell to zero.')
            if consecutive and balance is not None and old['balance'] is not None and old['balance'] - balance >= 250000:
                record('Balance decrease', f'The observed balance fell by {old["balance"] - balance:,} aUEC.')
            for contract_id, owner, title, model in missions:
                if label(owner) == pilot and contract_id not in profile['missions']:
                    profile['missions'][contract_id] = wall
                    record('Mission objectives', f'Completed all tracked objectives for {title}.', label(model))

            if not consecutive or not same_ship:
                self.pending = None
                if key and not dead and wall - profile['last_callback'] >= 1800:
                    event = next((e for e in reversed(profile['events']) if e['ship'] == key and wall - e['at'] >= 3600
                                  and str(e['at']) not in callbacks), None)
                    flown_time = profile['ships'].get(key, {}).get('seconds', 0)
                    others = [s['seconds'] for model, s in profile['ships'].items() if model != key]
                    if event:
                        self.pending = (now + 90, event)
                    elif flown_time >= 1800 and (not others or flown_time > max(others)) and key not in callbacks:
                        self.pending = (now + 90, {'kind': 'Familiar ship', 'ship': key,
                            'detail': f'We have spent {int(flown_time/60)} minutes flying {aboard} together.'})
            self.previous = dict(connection=connection, at=now, pilot=pilot, ship=key, aboard=aboard,
                                 flying=bool(flown), hull=hull, balance=balance, dead=dead, high_g=high_g)
            if now - self.last_save >= 15:
                self.last_save = now
                self.save()

    def callback(self, now, ready, professional=False):
        with self.lock:
            if self.pending and now > self.pending[0]:
                self.pending = None
            if not ready or not self.pending or now < self.next_callback:
                return None
            _, event = self.pending
            self.pending = None
            self.next_callback = now + 1800
            profile = self.pilots[self.pilot]
            profile['last_callback'] = time.time()
            remembered = profile.setdefault('remembered', {})
            remembered[str(event.get('at', event['ship']))] = True
            self.dirty = True
            self.save()
            if professional:
                return 'Previous flight record for this ship model. ' + event['detail']
            ending = {
                'Pilot death': 'That earlier flight ended in a detected pilot death.',
                'Hull loss': 'This model already went to zero hull. Keep this one above that.',
                'Mission objectives': 'This model already finished a contract. Do the next one clean.',
                'High-G pattern': 'This model has a high-G pattern on the record. Ease the stick.',
                'Balance decrease': 'The last balance drop on this model is still on the books.',
                'Familiar ship': 'We have flown this model before. The old record is still here.',
            }.get(event['kind'], '')
            return f'I remember this ship model. {event["detail"]} {ending}'.strip()

    def report(self):
        with self.lock:
            p = self.pilots.get(self.pilot)
            if not p:
                return 'Shared history requires an identified pilot in gameplay.', self.error or ''
            hours = p['seconds'] / 3600
            missions = len(p['missions'])
            lines = ['SHARED HISTORY // ' + self.pilot, f'Observed time together: {hours:.2f} h',
                     f'Missions with all tracked objectives completed: {missions}']
            ranked = sorted(p['ships'].values(), key=lambda s: s['seconds'], reverse=True)
            for ship in ranked[:10]:
                lines.append(f'{ship["name"]}: {ship["seconds"]/60:.1f} min piloted, {ship["high_g"]} high-G episodes')
            for event in reversed(p['events'][-10:]):
                date = time.strftime('%Y-%m-%d', time.localtime(event['at']))
                model = f' [{event["ship"]}]' if event.get('ship') else ''
                lines.append(f'{date}{model} {event["detail"]}')
            if self.error:
                lines.append(self.error)
            familiar = 'Our flight record is just getting started.' if hours < 2 else 'I am getting to know your flying habits.' if hours < 10 else 'We have logged enough time together to know one another well.'
            top = f' The ship we have flown most is {ranked[0]["name"]}.' if ranked else ''
            return f'{familiar} We have completed the tracked objectives on {missions} missions.{top} The full record is in the terminal.', '\n'.join(lines)
