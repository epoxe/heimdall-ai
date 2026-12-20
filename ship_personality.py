"""Local, approximate ship prestige/role catalog; no invented SDK size field."""
import re

# Reactions intentionally rank by Heimdall's taste, not official hull-size numbers.
GROUPS = {
    'mining': ('prospector','mole','arrastra','orion','golem'),
    'salvage': ('vulture','reclaimer','fortune'),
    'elite': ('perseus','idris','polaris','javelin','kraken','bengal','pegasus'),
    'large': ('890jump','600i','carrack','hammerhead','nautilus','hullc','hulld','hulle','hercules','c2','m2','a2','starfarer','ironclad','odyssey','endeavor','liberator','galaxy','merchantman','pioneer'),
    'industrial': ('raft','freelancermax','hulla','hullb','caterpillar','starlancer','csv','srv','mule','nomad','vulcan','expanse'),
    'medium': ('constellation','andromeda','aquila','taurus','phoenix','corsair','cutlass','freelancer','zeus','vanguard','redeemer','retaliator','msr','mercury','terrapin','apollo','prowler','scorpius','f8c','f8a','sabre','guardian','spirit','a1','c1','e1'),
    'small': ('aurora','mustang','arrow','gladius','hornet','f7c','f7a','avenger','buccaneer','100i','125a','135c','300i','315p','325a','350r','85x','m50','razor','pisces','c8','c8r','c8x','cutter','herald','khartu','tana','sen','kore','reliant','talon','blade','glaive','syulen','hawk','fury','merlin','archimedes','g12'),
}
PREFIXES = ('rsi','anvl','anvil','aegs','aegis','drak','drake','misc','mrai','mirai','orig','origin','crus','crusader','argo','cnou','consolidatedoutland','aopo','gatac','grin','greycat','banu','esperia','xian','vnda','tmbl','tumbril','krig','kruger')

def classify(state):
    kind=state.get('type')
    if kind not in (None,0,1,'VEHICLE_TYPE_UNSPECIFIED','VEHICLE_TYPE_SPACESHIP'):return None
    raw=str(state.get('class_name') or state.get('name') or '')
    words=re.findall(r'[a-z0-9]+',raw.lower())
    if not words:return None
    if words[0] in PREFIXES:words=words[1:]
    compact=''.join(words)
    matches=[(len(alias),group) for group,aliases in GROUPS.items() for alias in aliases if compact.startswith(alias)]
    group=max(matches,default=(0,'unknown'))[1]
    # Prefer localized display name; clean SDK-style identifiers and instance suffix.
    display=str(state.get('name') or raw)
    if '_' in display:
        parts=re.sub(r'_\d+$','',display).split('_')
        if parts and parts[0].lower() in PREFIXES:parts=parts[1:]
        display=' '.join(parts)
    display=re.sub(r'[^\w -]','',display).strip()[:64] or 'ship'
    return group,display

def reaction(state,rng,professional=False,last=None,roast=True):
    info=classify(state)
    if info is None:return None
    group,ship=info
    if professional or not roast:return f'{ship} detected. Ready for your next assignment.'
    from dynamic_banter import Cue
    return Cue('ship',{'ship':ship,'ship_group':group})
