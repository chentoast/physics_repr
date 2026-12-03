"""Regenerate main-text scatterplots from cached data and refresh notebook outputs.
Run with .venv/bin/python; no model simulations or fits are performed.
"""
from pathlib import Path
import os,sys,json,io,base64,contextlib
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from functools import lru_cache
from importlib import reload
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'models'),str(ROOT/'navigation')]
os.chdir(ROOT/"navigation")
import jit

def run_notebook(name,setup,plots):
 p=ROOT/name;n=json.loads(p.read_text());os.chdir(p.parent)
 env=dict(np=np,pd=pd,plt=plt,json=json,os=os,sys=sys,lru_cache=lru_cache,jit=jit,reload=reload)
 plt.style.use(ROOT/'plotStyle.mplstyle')
 for i in setup:
  s=''.join(n['cells'][i]['source'])
  if name.startswith('data/exp1') and i==13:s=s.replace('import process_model','')
  exec(s,env)
 for i,stem in plots:
  out=io.StringIO()
  with contextlib.redirect_stdout(out):exec(''.join(n['cells'][i]['source']),env)
  fig=plt.gcf();b=io.BytesIO();fig.savefig(b,format='png',dpi=180,bbox_inches='tight')
  (ROOT/'figures'/f'{stem}.png').write_bytes(b.getvalue())
  n['cells'][i]['outputs']=[dict(output_type='stream',name='stdout',text=out.getvalue().splitlines(True)),dict(output_type='display_data',data={'image/png':base64.b64encode(b.getvalue()).decode(),'text/plain':['<Figure>']},metadata={})]
  print(name,i,out.getvalue().strip())
  plt.close('all')
 p.write_text(json.dumps(n,indent=1,ensure_ascii=False)+'\n')
run_notebook('navigation/viz.ipynb',[0,2],[(3,'jit_navigation_threeplots')])
run_notebook('data/exp1/exp1_analysis.ipynb',[1,7,13],[(16,'plinko_model_correct'),(20,'plinko_confidence')])
run_notebook('data/exp_vgc2/exp_vgc2_analyses.ipynb',[0,2,3,9,13,14,18],[(15,'exp_vgc_jit'),(19,'exp_vgc_vgc')])
