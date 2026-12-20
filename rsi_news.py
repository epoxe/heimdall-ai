"""Bounded, read-only public Comm-Link updates. All HTTP runs off the UI thread."""
from dataclasses import dataclass, replace
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, urljoin
import json, random, re, threading, time

INDEX='https://robertsspaceindustries.com/en/comm-link'
HOST='robertsspaceindustries.com'
REFRESH_SECONDS=1800
MAX_BYTES=3_000_000
ARTICLE_PATH=re.compile(r'^/(?:en/)?comm-link/[a-z-]+/(\d+)-[A-Za-z0-9_-]+/?$',re.I)

@dataclass(frozen=True)
class Article:
    id: str
    title: str
    url: str
    age: str
    preview: str
    body: str=''
    def facts(self):
        return {'article_id':self.id,'headline':self.title,'published_age':self.age,'article_preview':self.preview,'article_excerpt':self.body}

def tidy(s):return ' '.join(s.split())

def article_url(href):
    u=urlsplit(urljoin(INDEX+'/',href))
    if u.scheme!='https' or u.netloc.lower()!=HOST:return None
    m=ARTICLE_PATH.fullmatch(u.path)
    if not m:return None
    path=u.path if u.path.startswith('/en/') else '/en'+u.path
    return (m.group(1),'https://'+HOST+path.rstrip('/'))

def age_seconds(age):
    a=tidy(age).lower().removeprefix('posted:').strip()
    if a in ('just now','today','a moment ago'):return 0
    if a=='yesterday':return 86400
    m=re.fullmatch(r'(\d+|a|an|one)\s+(second|minute|hour|day|week)s?\s+ago',a)
    if not m:return None
    return (int(m.group(1)) if m.group(1).isdigit() else 1)*{'second':1,'minute':60,'hour':3600,'day':86400,'week':604800}[m.group(2)]

class Node:
    def __init__(self,tag='',attrs=(),parent=None):self.tag=tag;self.attrs=dict(attrs);self.parent=parent;self.children=[]
    def nodes(self):
        # Iterative traversal avoids recursion on pathological markup.
        todo=[self]
        while todo:
            n=todo.pop();yield n;todo.extend(reversed([x for x in n.children if isinstance(x,Node)]))
    def by_class(self,c):return next((n for n in self.nodes() if c in n.attrs.get('class','').split()),None)
    def text(self):
        parts=[];todo=[self]
        while todo:
            n=todo.pop()
            if isinstance(n,str):parts.append(n)
            elif n.tag not in ('script','style','noscript','nav','footer','svg','iframe','template') and 'hidden' not in n.attrs and n.attrs.get('aria-hidden')!='true':todo.extend(reversed(n.children))
        return tidy(' '.join(parts))
class Parser(HTMLParser):
    VOID=set('area base br col embed hr img input link meta param source track wbr'.split())
    def __init__(self):super().__init__(convert_charrefs=True);self.root=Node();self.stack=[self.root]
    def handle_starttag(self,t,attrs):
        n=Node(t,attrs,self.stack[-1]);self.stack[-1].children.append(n)
        if t not in self.VOID:self.stack.append(n)
    def handle_startendtag(self,t,attrs):
        self.handle_starttag(t,attrs)
        if t not in self.VOID:self.handle_endtag(t)
    def handle_endtag(self,t):
        for i in range(len(self.stack)-1,0,-1):
            if self.stack[i].tag==t:del self.stack[i:];break
    def handle_data(self,d):
        if self.stack[-1].tag not in ('script','style','noscript','template'):self.stack[-1].children.append(d)

def parse(html):
    p=Parser();p.feed(html[:MAX_BYTES]);p.close();return p.root

def parse_cards(html):
    results=[];seen=set()
    for n in parse(html).nodes():
        if n.tag!='a' or 'hub-block' not in n.attrs.get('class','').split():continue
        link=article_url(n.attrs.get('href',''));title=n.by_class('title');age=n.by_class('time_ago');body=n.by_class('body')
        if not link or link[0] in seen or not title or not age:continue
        date=age.by_class('value');date=(date or age).text().removeprefix('Posted:').strip();seconds=age_seconds(date)
        headline=title.text()[:220];preview=body.text()[:1600] if body else ''
        if not headline or seconds is None or seconds>14*86400:continue
        seen.add(link[0]);results.append(Article(link[0],headline,link[1],date,preview))
    return results

def parse_article(html,title):
    root=parse(html)
    def norm(t):return re.sub(r'[^\w]+',' ',t.casefold()).strip()
    target=norm(title)
    for n in root.nodes():
        if n.tag!='h1' or norm(n.text())!=target:continue
        # Prefer the article's own container over the global navigation shell.
        best='';parent=n.parent
        for _ in range(8):
            if not parent or parent.tag in ('body','html',''):break
            if any(c.tag in ('nav','footer','header') for c in parent.children if isinstance(c,Node)):break
            text=parent.text()
            if len(text)>15000:break
            if len(text)>len(best):best=text
            if parent.tag in ('article','main') or 'sd-main' in parent.attrs.get('class','').split():break
            parent=parent.parent
        return best[:4200] if len(best)>len(title)+80 else ''
    return ''

def download(url):
    import requests
    # Only the public official index and article URLs. No session credentials or redirect following.
    if url!=INDEX and not article_url(url):raise ValueError('Non-Comm-Link source')
    with requests.get(url,headers={'User-Agent':'HEIMDALL-CommLink/1.0 (personal game news reader)','Accept':'text/html'},timeout=(5,10),stream=True,allow_redirects=False) as r:
        if r.status_code!=200:raise RuntimeError('Comm-Link returned HTTP '+str(r.status_code))
        if 'html' not in r.headers.get('Content-Type','').lower():raise ValueError('Not an HTML page')
        data=bytearray()
        for chunk in r.iter_content(65536):
            data.extend(chunk)
            if len(data)>MAX_BYTES:raise ValueError('Comm-Link response too large')
        return data.decode(r.encoding or 'utf-8',errors='replace')

class NewsService:
    def __init__(self,path,fetch=download,clock=time.monotonic,delay=random.uniform):
        self.path=Path(path);self.fetch=fetch;self.clock=clock;self.delay=delay;self.lock=threading.Lock()
        self.seen=set();self.candidate=None;self.fetched_at=-1e9;self.next_at=clock()+300
        self.closed=threading.Event();self.thread=None
        try:
            saved=json.loads(self.path.read_text(encoding='utf-8'))
            if isinstance(saved,list):self.seen={str(x) for x in saved if str(x).isdigit()}
        except (OSError,ValueError,TypeError):pass
    def start(self,enabled):
        def run():
            if self.closed.wait(60):return
            while not self.closed.is_set():
                if enabled():
                    self.refresh()
                    if self.closed.wait(REFRESH_SECONDS):return
                elif self.closed.wait(30):return
        self.thread=threading.Thread(target=run,name='Heimdall Comm-Link reader',daemon=True);self.thread.start()
    def close(self):self.closed.set()
    def refresh(self):
        try:articles=parse_cards(self.fetch(INDEX))
        except Exception:return False
        with self.lock:seen=set(self.seen)
        # Preserve the site's New sort; avoid store-only listings and previews without information.
        choices=[a for a in articles if a.id not in seen and a.preview and not re.search(r'monthly store bundle|jump point now available',a.title,re.I)]
        candidate=choices[0] if choices else None
        if candidate:
            try:candidate=replace(candidate,body=parse_article(self.fetch(candidate.url),candidate.title))
            except Exception:pass # A real published card is sufficient for a modest headline briefing.
        with self.lock:
            self.candidate=candidate;self.fetched_at=self.clock()
        return bool(candidate)
    def get(self,now):
        with self.lock:
            a=self.candidate
            return a if a and a.id not in self.seen and now-self.fetched_at<REFRESH_SECONDS+300 and now>=self.next_at else None
    def reserve(self,now):
        with self.lock:self.next_at=now+self.delay(1200,1800)
    def mark_seen(self,id):
        if not str(id).isdigit():return
        with self.lock:
            self.seen.add(str(id));self.seen=set(sorted(self.seen,key=int)[-1000:])
            try:
                tmp=self.path.with_suffix('.tmp');tmp.write_text(json.dumps(sorted(self.seen,key=int)),encoding='utf-8');tmp.replace(self.path)
            except OSError:pass
    def is_current(self,id,now):
        with self.lock:return str(id) not in self.seen and self.candidate is not None and self.candidate.id==str(id) and now-self.fetched_at<REFRESH_SECONDS+300
    def source(self,id):
        with self.lock:return self.candidate if self.candidate and self.candidate.id==str(id) else None
