"""Build ordered-pair controls from observed first reveals and cached JIT orders.
Cursor travel is potential straight-line travel from the previous first-reveal tile
(or the central starting click), not the realized path length to the chosen item.
"""
from pathlib import Path
import json,zipfile,itertools
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];NAV=ROOT/'navigation';OUT=NAV/'output/hover_order_controls';OUT.mkdir(exist_ok=True)
def load(ex,name):
 # Ho et al.'s files, copied into navigation/data by get_ho_data.py
 path=NAV/'data'/name.format('' if ex=='exp4a' else '-2')
 if path.suffix!='.zip':return json.loads(path.read_text())
 with zipfile.ZipFile(path) as z:return json.loads(z.read(z.namelist()[0]))
def walk(o):
 if isinstance(o,dict):
  if o.get('type')=='GridNavigationHoverReveal':yield o
  for v in o.values():yield from walk(v)
 elif isinstance(o,list):
  for v in o:yield from walk(v)
rows=[];choices=[];audit={}
for ex in ['exp4a','exp4b']:
 config={}
 for t in walk(load(ex,'hovering-config{}.json')):
  p=t['trialparams']
  if 'transformation' not in p:continue
  key=(p['grid'],p['transformation']);arr=t['taskparams']['feature_array']
  if key in config:assert config[key]==arr
  config[key]=arr
 model=json.loads((NAV/f'output/hover_order_prototype/{ex}_model_sequences.json').read_text())['runs'];pair={}
 for grid,seqs in model.items():
  ranks=[{o:i for i,g in enumerate(seq) for o in g} for seq in seqs];obs=sorted({o for r in ranks for o in r})
  for a,b in itertools.combinations(obs,2):
   vals=[(r[a]<r[b])+.5*(r[a]==r[b]) for r in ranks if a in r and b in r];n=len(vals)
   if n>=20:pair[(grid,a,b)]=np.log((sum(vals)+.5)/(n-sum(vals)+.5))
 nav=pd.DataFrame(load(ex,'all-navigation-trials{}.json.zip'));h=pd.DataFrame(load(ex,'hovering-data-trials{}.json'))
 keys=set(map(tuple,h[['sessionId','round','grid','transformation']].drop_duplicates().to_numpy()));pids={p:i for i,p in enumerate(sorted(h.sessionId.unique()))}
 model_priority={}
 for grid,seqs in model.items():
  vals={}
  for seq in seqs:
   n=sum(map(len,seq));offset=0
   if n<2:continue
   for group in seq:
    rank=offset+(len(group)+1)/2
    for o in group:vals.setdefault(o,[]).append((rank-1)/(n-1))
    offset+=len(group)
  for o,v in vals.items():
   if len(v)>=20:model_priority[(grid,o)]=-float(np.mean(v))
 firstexp=nav.groupby(['sessionId','grid'])['round'].min().to_dict();verified=0;dropped=0
 for row in nav.itertuples():
  if (row.sessionId,row.round,row.grid,row.transformation) not in keys:continue
  arr=config[(row.grid,row.transformation)];H=len(arr);W=len(arr[0]);grid=row.grid.split('-')[1]
  points={o:np.array([(x,H-1-y) for y,line in enumerate(arr) for x,ch in enumerate(line) if ch==o],float) for o in set(''.join(arr))}
  start=points['S'][0];center=np.array([W//2,H//2]);cut=row.navigationData[0]['response_datetime']
  assert np.array_equal(start,row.navigationData[0]['state'])
  first={}
  for e in sorted(row.mouseHoverData,key=lambda x:x['enterTime']):
   if not str(e['obstacle']).isdigit() or e['enterTime']>=cut:continue
   o=str(e['obstacle']);assert arr[H-1-e['y']][e['x']]==o;verified+=1;first.setdefault(o,e)
  seq=list(first)
  def distance(origin,o):return np.sqrt(((points[o]-origin)**2).sum(1)).min()
  for ia,a0 in enumerate(seq):
   # Only reveal history before either member enters the representation defines cursor origin.
   origin=center if ia==0 else np.array([first[seq[ia-1]]['x'],first[seq[ia-1]]['y']])
   candidates=[o for o in seq[ia:] if (grid,o) in model_priority]
   if len(candidates)>=2 and a0 in candidates:
    for o in candidates:
     choices.append(dict(experiment=ex,participant=f'{ex}_{pids[row.sessionId]}',grid=grid,choice=f'{ex}_{pids[row.sessionId]}_{int(row.round)}_{ia}',chosen=int(o==a0),jit=model_priority[(grid,o)],start=-distance(start,o),cursor=-distance(origin,o),first_exposure=int(row.round==firstexp[(row.sessionId,row.grid)])))
   for b0 in seq[ia+1:]:
    a,b=sorted([a0,b0]);key=(grid,a,b)
    if key not in pair:dropped+=1;continue
    if first[a]['enterTime']==first[b]['enterTime']:continue
    rows.append(dict(experiment=ex,participant=f'{ex}_{pids[row.sessionId]}',grid=grid,grid_pair=f'{grid}_{a}_{b}',trial=f'{ex}_{pids[row.sessionId]}_{int(row.round)}',a_first=int(a==a0),jit=pair[key],start=distance(start,b)-distance(start,a),cursor=distance(origin,b)-distance(origin,a),first_choice=int(ia==0),first_exposure=int(row.round==firstexp[(row.sessionId,row.grid)])))
 audit[ex]=dict(verified_event_coordinates=verified,excluded_low_model_coverage_pairs=dropped)
d=pd.DataFrame(rows)
for ex,ix in d.groupby('experiment').groups.items():
 audit[ex]['rows']=len(ix);audit[ex]['scales']={}
 for c in ['jit','start','cursor']:
  scale=float(d.loc[ix,c].std());audit[ex]['scales'][c]=scale;d.loc[ix,c+'_z']=d.loc[ix,c]/scale
 d.loc[ix].to_csv(OUT/f'{ex}_pairs.csv',index=False)
(OUT/'audit.json').write_text(json.dumps(audit,indent=2));print(json.dumps(audit,indent=2))

c=pd.DataFrame(choices)
for ex,ix in c.groupby('experiment').groups.items():
 for v in ['jit','start','cursor']:c.loc[ix,v+'_z']=c.loc[ix,v]/c.loc[ix,v].std()
 c.loc[ix].to_csv(OUT/f'{ex}_choices.csv',index=False)
