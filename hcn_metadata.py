"""Read only HCN's public web-player JSON metadata, never a second audio stream."""
from html import unescape
import json
from urllib.request import Request,urlopen
from urllib.parse import urlencode
from radio_tracks import parse_track

BASE='https://www.hcnradio.com'
# Provider's private web-player IDs differ from its public network-board IDs.
STATION_IDS={
    'Radio One':('radio1','radio-one'),
    'Radio Two':('radio2','radio-two'),
    'Investigative':('investigative','investigative'),
    'Beats':('music','beats'),
    'Classical':('classical','classical'),
}
LIMIT=65536
def read_json(url):
    req=Request(url,headers={'Accept':'application/json','User-Agent':'HEIMDALL HCN metadata/1.8.3','Cache-Control':'no-cache'})
    with urlopen(req,timeout=4) as response:
        data=response.read(LIMIT+1)
        if len(data)>LIMIT:raise ValueError('HCN response too large')
    result=json.loads(data)
    if not isinstance(result,dict):raise ValueError('Invalid HCN metadata')
    return result

def clean_field(value):
    return unescape(value) if isinstance(value,str) else ''

def song(title,artist,raw,station):
    title,artist,raw=map(clean_field,(title,artist,raw))
    # Explicit fields are preferred, preserving hyphens inside real song titles.
    return parse_track('',artist,title,station) or parse_track(raw,artist,title,station) or parse_track(title,'','',station)

def parse_station(data,station):
    private,_=STATION_IDS[station]
    if not isinstance(data,dict) or data.get('station')!=private or data.get('success') is not True or not isinstance(data.get('playing'),bool):
        raise ValueError('Invalid or mismatched HCN station metadata')
    if not data['playing']:return None
    return song(data.get('title'),data.get('artist'),data.get('streamTitle'),station)

def parse_network(data,station):
    _,public=STATION_IDS[station]
    entries=data.get('stations')
    if not isinstance(entries,list):raise ValueError('Invalid HCN network metadata')
    for entry in entries:
        if isinstance(entry,dict) and entry.get('stationId')==public:
            if entry.get('status')=='offline':return None
            if entry.get('status')!='online':raise ValueError('Unknown HCN station status')
            track=entry.get('nowPlaying') or {}
            if not isinstance(track,dict):raise ValueError('Invalid HCN track')
            return song(track.get('title'),track.get('artist'),' ',station)
    raise ValueError('Station not found in HCN network data')

def fetch_track(station,read=read_json):
    private,_=STATION_IDS[station]
    try:
        data=read(BASE+'/api/radio/metadata?'+urlencode({'station':private}))
        return parse_station(data,station)
    except (OSError,ValueError,TypeError):
        # Same official public network-board endpoint used by HCN website.
        return parse_network(read(BASE+'/api/v1/broadcast/now-playing'),station)
