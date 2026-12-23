"""Local watch and flying reports from observed telemetry only."""
from flight_log import duration, label
from ship_alerts import readings, ratio
from flight_events import instruments
from missions import Contract

def watch_report(frame, location=None, mode=None, personality='Viking'):
    ship, values = readings(frame or {})
    name = label(ship.get('name')) or label(ship.get('class_name'))
    parts = []
    if personality == 'Professional':
        parts.append('Watch report.')
    elif personality == 'Viking':
        parts.append('Watch report. Pay attention.')
    else:
        parts.append('Watch report.')
    if location:
        parts.append('Reported location: ' + location + '.')
    else:
        parts.append('Current location not reported.')
    if name:
        parts.append('Vessel: ' + name + '.')
    else:
        parts.append('No ship state reported.')
    missing = []
    for key in ('Hull', 'Shields', 'Pilot'):
        value = values[key]
        if value is None:
            missing.append(key.lower() if key != 'Pilot' else 'pilot health')
        else:
            parts.append(('Pilot health' if key == 'Pilot' else key) + ' at ' + str(round(value * 100)) + ' percent.')
    bpm, g = instruments(frame or {})
    if bpm is not None:
        parts.append('Pilot heart rate ' + str(round(bpm)) + ' beats per minute.')
    if g is not None:
        parts.append('Current load ' + format(g, '.1f') + ' gees.')
    fuel = ((frame or {}).get('vehicle', {}).get('state', {}).get('flight', {}).get('instruments', {}) or {})
    hydrogen = ratio(fuel.get('hydrogen_fuel'))
    quantum = ratio(fuel.get('quantum_fuel'))
    if hydrogen is not None:
        parts.append('Hydrogen fuel at ' + str(round(hydrogen * 100)) + ' percent.')
    if quantum is not None:
        parts.append('Quantum fuel at ' + str(round(quantum * 100)) + ' percent.')
    if mode:
        parts.append('Operational mode: ' + str(mode) + '.')
    if missing:
        parts.append('Missing readings: ' + ', '.join(missing) + '.')
    if personality == 'Viking' and any(values[k] is not None and values[k] <= .5 for k in ('Hull', 'Shields', 'Pilot')):
        parts.append('Those numbers are not a suggestion.')
    spoken = ' '.join(parts)
    terminal = 'WATCH REPORT\n' + spoken
    return spoken, terminal

def flying_report(session, peaks=None, personality='Viking', roast=False):
    data = session.snapshot() if session is not None else None
    peaks = list(peaks or [])
    if not data or not data.get('seen_game'):
        spoken = 'No gameplay telemetry has been received this session, so I will not grade flying I did not see.'
        return spoken, 'FLYING REPORT\n' + spoken
    ships = data.get('ships') or []
    missions = data.get('missions') or []
    parts = []
    if personality == 'Viking':
        parts.append('Flying report. Facts only.')
    else:
        parts.append('Flying report.')
    parts.append('Observed time in game: ' + duration(data.get('seconds') or 0) + '.')
    parts.append('Distinct ship models flown: ' + str(len(ships)) + '.')
    parts.append('Tracked missions with all visible objectives completed: ' + str(len(missions)) + '.')
    if peaks:
        parts.append('Completed high-G maneuvers recorded: ' + str(len(peaks)) + '. Peak recorded load: ' + format(max(peaks), '.1f') + ' gees.')
    else:
        parts.append('No completed high-G maneuver has been recorded this flight log.')
    if personality == 'Viking' and roast and peaks and max(peaks) >= 8:
        parts.append('You are yanking the stick hard. That is a reading, not a compliment.')
    elif personality == 'Viking' and missions:
        parts.append('You finished work. Do not get smug yet.')
    elif personality == 'Viking':
        parts.append('Show me a clean run before you ask for praise.')
    spoken = ' '.join(parts)
    lines = ['FLYING REPORT', spoken, 'Only observed gameplay counts. Unnamed duplicate hulls cannot be distinguished. High-G peaks come from the local flight log.']
    return spoken, '\n'.join(lines)

def _landed(frame):
    state = ((frame or {}).get('vehicle', {}) or {}).get('state', {}) or {}
    flight = (state.get('flight', {}) or {}).get('state', {}) or {}
    landed = flight.get('is_landed')
    return landed if type(landed) is bool else None

def _gear(frame):
    state = ((frame or {}).get('vehicle', {}) or {}).get('state', {}) or {}
    raw = ((state.get('flight', {}) or {}).get('state', {}) or {}).get('gear')
    if raw in (3, 'VEHICLE_COMPONENT_DEPLOYMENT_STATE_DEPLOYED'):
        return 'deployed'
    if raw in (1, 'VEHICLE_COMPONENT_DEPLOYMENT_STATE_RETRACTED'):
        return 'retracted'
    if raw in (2, 4, 'VEHICLE_COMPONENT_DEPLOYMENT_STATE_DEPLOYING', 'VEHICLE_COMPONENT_DEPLOYMENT_STATE_RETRACTING'):
        return 'moving'
    return None

def landing_report(frame, personality='Viking'):
    if not frame:
        spoken = 'No fresh telemetry. I will not grade a landing I cannot see.'
        return spoken, 'LANDING REPORT\n' + spoken
    ship, values = readings(frame)
    name = label(ship.get('name')) or label(ship.get('class_name'))
    landed = _landed(frame)
    parts = []
    if personality == 'Viking':
        parts.append('Landing report. Facts only.')
    else:
        parts.append('Landing report.')
    if name:
        parts.append('Vessel: ' + name + '.')
    else:
        parts.append('No ship state reported.')
    if landed is True:
        parts.append('The ship is reporting a landed state.')
    elif landed is False:
        parts.append('The ship is not reporting a landed state.')
    else:
        parts.append('Landing state not reported.')
    gear = _gear(frame)
    if gear:
        parts.append('Landing gear reported ' + gear + '.')
    else:
        parts.append('Landing gear state not reported.')
    for key in ('Hull', 'Shields'):
        value = values.get(key)
        if value is None:
            parts.append(key + ' reading unavailable.')
        else:
            parts.append(key + ' at ' + str(round(value * 100)) + ' percent.')
    fuel = ((frame.get('vehicle', {}) or {}).get('state', {}) or {}).get('flight', {}).get('instruments', {}) or {}
    hydrogen = ratio(fuel.get('hydrogen_fuel'))
    if hydrogen is not None:
        parts.append('Hydrogen fuel at ' + str(round(hydrogen * 100)) + ' percent.')
    if personality == 'Viking' and landed is True:
        parts.append('We are on the ground. I will not invent how pretty that landing was.')
    elif personality == 'Viking' and landed is False:
        parts.append('Get it down before you ask me how it looked.')
    spoken = ' '.join(parts)
    return spoken, 'LANDING REPORT\n' + spoken

def orders_report(frame, location=None, mode=None, personality='Viking'):
    if not frame:
        spoken = 'No fresh telemetry. I cannot brief orders I cannot see.'
        return spoken, 'ORDERS\n' + spoken
    ship, _ = readings(frame)
    name = label(ship.get('name')) or label(ship.get('class_name'))
    actor = ((frame.get('actor', {}) or {}).get('state', {}) or {})
    details = ((actor.get('tracked_contract') or {}) if isinstance(actor.get('tracked_contract'), dict) else {}).get('details')
    contract = Contract.from_details(details) if isinstance(details, dict) else None
    quantum = ((frame.get('vehicle', {}) or {}).get('state', {}) or {}).get('quantum_travel', {}) or {}
    traveling = quantum.get('state') in (4, 'QUANTUM_TRAVEL_STATE_TRAVELING')
    dest = label((quantum.get('destination') or {}) if isinstance(quantum.get('destination'), dict) else quantum.get('destination'))
    parts = []
    if personality == 'Viking':
        parts.append('Orders. Listen.')
    else:
        parts.append('Current orders.')
    parts.append('Reported location: ' + location + '.' if location else 'Current location not reported.')
    parts.append('Vessel: ' + name + '.' if name else 'No ship state reported.')
    if mode:
        parts.append('Operational mode: ' + str(mode) + '.')
    landed = _landed(frame)
    if landed is True:
        parts.append('Ship reports landed.')
    elif landed is False:
        parts.append('Ship does not report landed.')
    if traveling:
        parts.append('Quantum transit in progress' + ((' toward ' + dest) if dest else '') + '.')
        eta = quantum.get('eta_seconds')
        if type(eta) in (int, float) and eta >= 0:
            parts.append('Estimated arrival in ' + duration(round(eta)) + '.')
    if contract:
        parts.append('Tracked contract: ' + (contract.title or 'unnamed') + '.')
        if contract.objective:
            parts.append('Current objective: ' + contract.objective.rstrip('.') + '.')
        elif contract.counts:
            parts.append(str(contract.counts[0]) + ' of ' + str(contract.counts[1]) + ' visible objectives completed.')
        else:
            parts.append('Current objective not yet reported by telemetry.')
    else:
        parts.append('No tracked contract reported.')
    if personality == 'Viking':
        parts.append('That is the job I can see. Do the next real step.')
    spoken = ' '.join(parts)
    return spoken, 'ORDERS\n' + spoken

def praise_report(session, personality='Viking', roast=False):
    data = session.snapshot() if session is not None else None
    if not data or not data.get('seen_game'):
        spoken = 'No gameplay telemetry this session. I will not praise flying I did not see.'
        return spoken, 'PRAISE\n' + spoken
    missions = data.get('missions') or []
    ships = data.get('ships') or []
    parts = ['Praise report. Observed results only.']
    parts.append('Observed time in game: ' + duration(data.get('seconds') or 0) + '.')
    parts.append('Distinct ship models flown: ' + str(len(ships)) + '.')
    parts.append('Tracked missions with all visible objectives completed: ' + str(len(missions)) + '.')
    if missions:
        if personality == 'Viking' and roast:
            parts.append('You finished work. That was adequate. Do not get used to the compliment.')
        elif personality == 'Viking':
            parts.append('You finished work. Noted.')
        else:
            parts.append('Those completed objectives are on the record.')
    elif personality == 'Viking':
        parts.append('Bring me a finished job before you ask for praise.')
    else:
        parts.append('No completed tracked mission is on the record yet.')
    spoken = ' '.join(parts)
    return spoken, 'PRAISE\n' + spoken
