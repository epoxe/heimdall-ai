"""Speech-only pronunciation rules for Star Citizen names and Roman numerals."""
import re
import unicodedata

_CANONICAL = re.compile(r'M{0,3}(?:CM|CD|D?C{0,3})(?:XC|XL|L?X{0,3})(?:IX|IV|V?I{0,3})')
_VALUES = dict(I=1,V=5,X=10,L=50,C=100,D=500,M=1000)
_SMALL = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
_TENS = 'zero ten twenty thirty forty fifty sixty seventy eighty ninety'.split()
# Known celestial systems and named bodies, plus explicit numbering contexts.
_CONTEXT = (
    r'Nyx|Nix|Stanton|Sol|Terra|Pyro|Idris|Garron|Vega|Caliban|Virgil|Tiber|Orion|Croshaw|Davien|'
    r'Magnus|Hurston|Crusader|ArcCorp|microTech|Elysium|Tohil|Castra|Bremen|Odin|Hades|'
    r'Rhetor|Kilian|Kallis|Goss|Nul|Nexus|Oretani|Chronos|Osiris|Banshee|Ellis|'
    r'planet|moon|chapter|act|phase|stage|part|section|volume|type|model|mark|mk\.?|level|'
    r'roman numeral|king|imperator|Messer|Henry|Elizabeth|generation|episode|war|sector'
)
_CONTEXTUAL = re.compile(r'\b(?P<name>(?i:'+_CONTEXT+r'))\s+(?P<roman>[IVXLCDM]+)(?![\w-])')
# Unambiguous common multicharacter numerals. Larger or acronym-like forms
# need explicit context; never reinterpret ship and equipment designators.
_COMMON = re.compile(r'(?<![\w-])(?:II|III|IV|VI|VII|VIII|IX|XI|XII|XIII|XIV|XV|XVI|XVII|XVIII|XIX|XX|XXI|XXII|XXIII|XXIV|XXV|XXVI|XXVII|XXVIII|XXIX|XXX|XXXI|XXXII|XXXIII|XXXIV|XXXV|XXXVI|XXXVII|XXXVIII|XXXIX)(?![\w-])')
_PRONOUN_AFTER = re.compile(r'\s+(?:am|was|were|have|had|will|would|can|could|should|shall|think|believe|know|recommend|suggest|need|want|mean|say|saw|went|found|remember|hope|expect|do|did|feel|like|prefer)\b',re.I)
_IV_MEDICAL = re.compile(r'\s+(?:drip|line|fluid|bag|infusion|therapy|access|catheter|medication|injection)\w*\b',re.I)

def roman_value(token):
    if not token or not _CANONICAL.fullmatch(token):
        return None
    total=0
    for i,ch in enumerate(token):
        val=_VALUES[ch]
        total += -val if i+1<len(token) and val<_VALUES[token[i+1]] else val
    return total

def number_words(n):
    if n<20:return _SMALL[n]
    if n<100:return _TENS[n//10]+(' '+_SMALL[n%10] if n%10 else '')
    unit,label=(1000,'thousand') if n>=1000 else (100,'hundred')
    return number_words(n//unit)+' '+label+(' '+number_words(n%unit) if n%unit else '')

def normalize_pronunciation(text):
    # Normalize only Unicode Roman numeral characters rather than all Unicode.
    s=re.sub(r'[\u2160-\u217f]',lambda m:unicodedata.normalize('NFKC',m[0]).upper(),str(text))
    def nyx_number(m):
        token=m['number']
        if token.isdigit():n=int(token)
        else:
            n=roman_value(token.upper())
            if token.upper()=='I' and m['sep'].isspace() and _PRONOUN_AFTER.match(s,m.end()):
                # Strong first-person phrases stay pronouns. A leading planet
                # name followed by "was" or another shared verb is normally
                # the subject of a description, unless a location preposition
                # explicitly establishes the conversational setting.
                following=s[m.end():].lstrip().split(maxsplit=1)[0].lower().strip('.,!?')
                before=s[:m.start()].rstrip()
                after_location=bool(re.search(r'\b(?:in|at|from|through|to|near|around|within)\s*$',before,re.I))
                if following not in ('was','were','will','would','could','should','can','had','did','have') or after_location:
                    return m[0]
        return 'Nix '+number_words(n) if n is not None and 1<=n<=3999 else m[0]
    s=re.sub(r'(?<![\w-])(?i:nyx|nix)(?P<sep>[\s_-]+)(?P<number>[1-9][0-9]{0,3}|(?i:iii|ii|iv|viii|vii|vi|v|ix|x|i))(?![\w-])',nyx_number,s)
    def contextual(m):
        token=m['roman'];n=roman_value(token)
        if n is None or (token=='I' and _PRONOUN_AFTER.match(s,m.end())):return m[0]
        name=m['name']
        if re.fullmatch(r'mk\.?',name,re.I):name='Mark'
        return name+' '+number_words(n)
    s=_CONTEXTUAL.sub(contextual,s)
    def common(m):
        if m[0]=='IV' and _IV_MEDICAL.match(s,m.end()):return m[0]
        return number_words(roman_value(m[0]))
    s=_COMMON.sub(common,s)
    return re.sub(r'\bNyx\b','Nix',s,flags=re.I)
