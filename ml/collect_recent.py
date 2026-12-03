"""Bounded daily official-API sample. Raw logs/tags stay in runner temp storage.

Seeds come from the public current-season archive, independent of outcomes.
Only complete first-to-two sets bracketed by an older log entry are accepted.
No pick order is inferred from array positions. Nothing here publishes records.
"""
import concurrent.futures, datetime as dt, hashlib, json, re, threading, time
from pathlib import Path
import pyarrow as pa
import pyarrow.parquet as pq
import requests

class CollectionBlocked(ValueError): pass

COLUMNS=['battle_time','mode','map','record']+[f't{t}_b{i}_{f}' for t in [1,2] for i in range(3) for f in ['name','tag','power','elo']]

def teams(item):
    raw=item['battle']['teams']
    if len(raw)!=2 or any(len(t)!=3 for t in raw):raise ValueError('Not 3v3')
    ordered=sorted([sorted(t,key=lambda p:p['tag']) for t in raw],key=lambda t:tuple(p['tag'] for p in t))
    identities=[(p['tag'],p['brawler']['name']) for t in ordered for p in t]
    if len({p[0] for p in identities})!=6:raise ValueError('Repeated players')
    return ordered,identities

def completed_row(game,perspective,start,end):
    if not game or not game[-1]['battle'].get('starPlayer'):return None
    try:
        initial,identity=teams(game[0]); mode=game[0]['event']['mode']; mp=game[0]['event']['map']
        if not isinstance(mp,str) or not mp:return None
        my=next(i for i,t in enumerate(initial) if any(p['tag']==perspective for p in t))
        wins=[0,0]; record=[]; previous=None
        for item in game:
            stamp=item['battleTime']
            if not start<=stamp<end or teams(item)[1]!=identity or item['event']['mode']!=mode or item['event']['map']!=mp:return None
            when=dt.datetime.strptime(stamp,'%Y%m%dT%H%M%S.%fZ')
            if previous is not None and not 0<(when-previous).total_seconds()<=1200:return None
            previous=when
            if max(wins)>=2:return None
            result=item['battle']['result']
            if result=='draw':record.append('D')
            elif result in ('victory','defeat'):
                winner=my if result=='victory' else 1-my;wins[winner]+=1;record.append(f'T{winner+1}')
            else:return None
        if max(wins)!=2:return None
        out={'battle_time':game[-1]['battleTime'],'mode':mode,'map':mp,'record':'-'.join(record)}
        for t,team in enumerate(initial,1):
            for i,p in enumerate(team):
                b=p['brawler']; rank=b.get('trophies'); power=b.get('power')
                if not isinstance(rank,int) or not 13<=rank<=22 or power!=11:return None
                for f,v in [('name',b['name']),('tag',p['tag']),('power',power),('elo',rank)]:out[f't{t}_b{i}_{f}']=v
        return out
    except (KeyError,ValueError,TypeError,StopIteration):return None

def rows_from_log(items,perspective,start,end):
    rows=[];current=[]
    for item in items:  # official order is newest first; no draft-order assumption
        battle=item.get('battle',{})
        if battle.get('type') not in ('soloRanked','teamRanked','ranked'):
            row=completed_row(list(reversed(current)),perspective,start,end)
            if row:rows.append(row)
            current=[];continue
        if battle.get('starPlayer'):
            row=completed_row(list(reversed(current)),perspective,start,end)
            if row:rows.append(row)
            current=[item]
        elif current:current.append(item)
    # Never accept the oldest open group: the API's rolling log can truncate it.
    return rows

def choose_seeds(path,limit,day):
    pf=pq.ParquetFile(path)
    cols=[f't{t}_b{i}_{f}' for t in [1,2] for i in range(3) for f in ['tag','elo']]
    table=pf.read_row_groups(list(range(max(0,pf.num_row_groups-3),pf.num_row_groups)),columns=cols).to_pandas()
    ranks={}
    for t in [1,2]:
        for i in range(3):
            for tag,rank in zip(table[f't{t}_b{i}_tag'],table[f't{t}_b{i}_elo']):
                if isinstance(tag,str) and re.fullmatch(r'#[A-Z0-9]+',tag) and 13<=rank<=22:ranks[tag]=rank
    bands=[[],[],[],[]]
    for tag,rank in ranks.items():bands[min(3,int((rank-13)//3))].append(tag)
    for b in bands:b.sort(key=lambda tag:hashlib.sha256((day+tag).encode()).digest())
    # Balance the seed bands; observed matches retain their actual historical rank.
    selected=[]
    for i in range(max(map(len,bands),default=0)):
        for b in bands:
            if i<len(b):selected.append(b[i])
            if len(selected)>=limit:return selected
    return selected

def collect(seed_path,output,token,regime,limit=3000,rate=5):
    if not 1<=rate<=10:raise ValueError('Collection rate must be between 1 and 10 requests/second.')
    now=dt.datetime.now(dt.timezone.utc);seeds=choose_seeds(seed_path,limit,now.date().isoformat())
    if not seeds:raise CollectionBlocked('No eligible current-season seed players are available.')
    lock=threading.Lock();next_call=[0.0];stop=threading.Event()
    def fetch(tag):
        for attempt in range(3):
            if stop.is_set():return []
            with lock:
                pause=max(0,next_call[0]-time.monotonic());next_call[0]=max(time.monotonic(),next_call[0])+1/rate
            time.sleep(pause)
            try:
                response=requests.get('https://bsproxy.royaleapi.dev/v1/players/%23'+tag[1:]+'/battlelog',headers={'Authorization':'Bearer '+token},timeout=20)
                if response.status_code in (401,403):
                    stop.set();raise CollectionBlocked('Official match collection was denied; check server-side API access.')
                if response.status_code==404:return []
                if response.status_code==429:
                    time.sleep(min(60,max(2,int(response.headers.get('Retry-After','5')))));continue
                response.raise_for_status()
                return rows_from_log(response.json().get('items',[]),tag,regime['start'],regime['end'])
            except CollectionBlocked:raise
            except Exception:
                if attempt==2:return None
                time.sleep(2)
        return None
    rows=[];failed=0
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        for i,result in enumerate(pool.map(fetch,seeds),1):
            if result is None:failed+=1
            else:rows.extend(result)
            if i%250==0:print(f'Official sample: {i} requests; {len(rows)} completed set observations; {failed} failed requests.',flush=True)
            if i>=100 and failed/i>.25:
                stop.set();raise CollectionBlocked('Too many official API requests failed; collection will retry on the next run.')
    # Raw records are temporary, never a GitHub artifact or static website asset.
    if not rows:raise CollectionBlocked('The official sample yielded no complete eligible Ranked sets; collection will retry.')
    table=pa.Table.from_pylist(rows);pq.write_table(table,output,compression='zstd')
    return {'requests':len(seeds),'failedRequests':failed,'setObservations':len(rows),'latestMatch':max(r['battle_time'] for r in rows)}

def merge_inputs(archive,recent,output):
    """Copy only model-input columns; prepare.py deduplicates perspectives/conflicts."""
    schema=pq.ParquetFile(archive).schema_arrow
    target=pa.schema([schema.field(c) for c in COLUMNS])
    with pq.ParquetWriter(output,target,compression='zstd') as writer:
        for path in [archive,recent]:
            for batch in pq.ParquetFile(path).iter_batches(batch_size=100000,columns=COLUMNS):
                writer.write_table(pa.Table.from_batches([batch]).cast(target))
