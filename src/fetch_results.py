"""Fetch and validate official district primary counts; never publish partial data."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse
import re, json
import pandas as pd
import geopandas as gpd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from bs4 import BeautifulSoup
from common import ROOT, PARTIES, validate_layout, validate_results

INDEX='https://www.vec.vic.gov.au/results/2026-results/district-election-page'
HOSTS={'vec.vic.gov.au','www.vec.vic.gov.au'}
GROUPS={'liberal':'coalition','the nationals':'coalition','national':'coalition','nationals':'coalition','australian labor party':'labor','the greens':'greens','one nation victoria':'one_nation'}

def key(s):
    return re.sub(r'[^a-z0-9]','',re.sub(r'\s+district\s*$','',s.strip(),flags=re.I).lower())

def get(url):
    with requests.Session() as s:
        s.mount('https://',HTTPAdapter(max_retries=Retry(total=3,backoff_factor=1,status_forcelist=[429,500,502,503,504])))
        r=s.get(url,timeout=(15,60),headers={'User-Agent':'Mozilla/5.0 (compatible; election-cartogram; github.com/smcateer/vic-primary-vote-hex-2026)'})
        r.raise_for_status()
        if urlparse(r.url).hostname not in HOSTS: raise ValueError('Unexpected host')
        return BeautifulSoup(r.content,'html.parser')

def integer(s):
    if not re.fullmatch(r'[\d,]+',s): raise ValueError(f'Invalid count: {s!r}')
    return int(s.replace(',',''))

def parse_district(page,name,url):
    text=page.get_text(' ',strip=True)
    h=page.find('h1')
    if h is None or key(re.sub(r'\s+results\s*$','',h.get_text(' ',strip=True),flags=re.I))!=key(name):
        raise ValueError(f'{name}: wrong page')
    match=re.search(r'Formal votes\s*:\s*([\d,]+)',text,re.I)
    updated=re.search(r'Last updated:\s*((?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),\s+\d{1,2}\s+\w+\s+\d{4}\s+\d{2}:\d{2}:\d{2})',text,re.I)
    if not match: raise ValueError(f'{name}: formal count missing')
    # The VEC omits the district update timestamp from its declared-results template.
    # Never substitute the fetch time, or relax the requirement for provisional results.
    declared=any(h.get_text(' ',strip=True).casefold()=='elected member'
                 for h in page.select('.election-results-list-view h2'))
    if not updated and (not declared or re.search(r'\bLast updated\s*:',text,re.I)):
        raise ValueError(f'{name}: update timestamp missing or invalid')
    formal=integer(match[1]); counts=dict.fromkeys(PARTIES,0); candidates=set(); found=False
    for table in page.select('table'):
        headers=' '.join(th.get_text(' ',strip=True).lower() for th in table.select('th'))
        if not ('candidate' in headers and 'party' in headers and re.search(r'1st\s+pref|first\s+pref',headers)): continue
        if found: raise ValueError(f'{name}: duplicate primary tables')
        found=True
        for tr in table.select('tr'):
            cells=[td.get_text(' ',strip=True) for td in tr.find_all('td',recursive=False)]
            if not cells: continue
            if len(cells)!=4 or not cells[0] or cells[0] in candidates: raise ValueError(f'{name}: invalid candidate row {cells}')
            candidates.add(cells[0]); n=integer(cells[2]); pct=float(cells[3].replace('%','').strip())
            if not formal or abs(100*n/formal-pct)>.011: raise ValueError(f'{name}: inconsistent candidate percentage')
            counts[GROUPS.get(cells[1].casefold(),'other')]+=n
    if not found or len(candidates)<2 or formal<=0 or sum(counts.values())!=formal: raise ValueError(f'{name}: incomplete primary count ({sum(counts.values())}/{formal})')
    return {'district':name,**{p:100*counts[p]/formal for p in PARTIES},'formal_votes':formal,**{p+'_votes':counts[p] for p in PARTIES},'vec_updated':updated[1] if updated else '','source_url':url}

def main():
    g=gpd.read_file(ROOT/'data/hex_layout.geojson'); validate_layout(g)
    names={key(n):n for n in g.district}; links={}
    for a in get(INDEX).select('a[href]'):
        url=urljoin(INDEX,a['href']); path=urlparse(url).path
        m=re.search(r'/results-by-district/(.+)-district-results/?$',path,re.I)
        if m and urlparse(url).hostname in HOSTS:
            k=key(m[1])
            if k in links and urlparse(links[k]).path.lower()!=path.lower(): raise ValueError(f'Duplicate district link: {k}')
            links[k]=url
    if set(links)!=set(names): raise ValueError(f'Unexpected district links: missing={set(names)-set(links)}, extra={set(links)-set(names)}')
    def task(k): return parse_district(get(links[k]),names[k],links[k])
    with ThreadPoolExecutor(max_workers=4) as pool: rows=list(pool.map(task,sorted(names)))
    r=pd.DataFrame(rows).sort_values('district'); validate_results(r,g.district)
    old=pd.read_csv(ROOT/'data/latest_results.csv')
    if 'formal_votes' in old:
        comparison=r.merge(old[['district','formal_votes']],on='district',suffixes=('','_previous'))
        if (comparison.formal_votes<comparison.formal_votes_previous*.90).any(): raise ValueError('Possible stale results: count fell >10% in a district')
    now=datetime.now(timezone.utc); stamp=now.strftime('%Y-%m-%dT%H%M%SZ')
    (ROOT/'data/history').mkdir(exist_ok=True)
    r.to_csv(ROOT/'data/latest_results.csv',index=False,float_format='%.8f')
    r.to_csv(ROOT/f'data/history/{stamp}.csv',index=False,float_format='%.8f')
    (ROOT/'data/metadata.json').write_text(json.dumps({'source':'Victorian Electoral Commission','source_url':INDEX,'fetched_at':now.isoformat(),'districts':len(r),'formal_votes':int(r.formal_votes.sum())},indent=2)+'\n')
if __name__=='__main__': main()
