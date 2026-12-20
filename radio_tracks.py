"""Track metadata and rate-limited, nonessential radio reactions."""
from dataclasses import dataclass
import random
import re

@dataclass(frozen=True)
class Track:
    artist: str
    title: str
    @property
    def display(self):return f'{self.artist} — {self.title}' if self.artist else self.title


def clean(value):
    return ' '.join(str(value or '').split())[:180].strip()

def parse_track(now_playing='',artist='',title='',station=''):
    raw,artist,title,station=map(clean,(now_playing,artist,title,station))
    reserved={'live broadcast','live stream','unknown','now playing','no metadata','stream','hcn radio',station.casefold(),('hcn '+station).casefold(),('hcn-'+station).casefold()}
    def valid(s):return bool(s and s.casefold() not in reserved and not re.match(r'https?://|^hcn(?:[ -]+radio)?(?:[ -]+(?:one|two|investigative|beats|classical))?$',s,re.I))
    if valid(raw):
        parts=re.split(r'\s+[-–—]\s+',raw,maxsplit=1)
        if len(parts)==2 and all(valid(p) for p in parts):return Track(*parts)
        # Only combine distinct fields if title agrees with the current ICY title.
        return Track(artist if valid(artist) and raw.casefold()==title.casefold() else '',raw)
    if valid(artist) and valid(title) and artist.casefold()!=title.casefold():return Track(artist,title)
    if valid(title):
        parts=re.split(r'\s+[-–—]\s+',title,maxsplit=1)
        if len(parts)==2 and all(valid(p) for p in parts):return Track(*parts)
    return None

class RadioCommentClock:
    """Roll once per newly observed track. Never accumulate a backlog."""
    def __init__(self,random_value=random.random,delay=random.uniform):
        self.random_value=random_value;self.delay=delay;self.last_key=None;self.pending=None;self.next_at=-1e9
    def poll(self,now,key,enabled,ready):
        if key!=self.last_key:
            self.last_key=key;self.pending=None
            if key is not None and enabled and now>=self.next_at and self.random_value()<.30:
                self.pending=(key,now+5,now+35)
        if not enabled or key is None:self.pending=None
        if self.pending:
            key,start,end=self.pending
            if now>end:self.pending=None
            elif ready and now>=start:
                self.pending=None;self.next_at=now+self.delay(480,720);return key
        return None
