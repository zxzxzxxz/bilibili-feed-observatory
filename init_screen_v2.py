import sys
sys.dont_write_bytecode=True
import hashlib, json
from pathlib import Path
from run_p1_validation import read_csv, dump
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs'/'P1_screen_v2'
source=ROOT/'outputs'/'P1_analysis_ready'/'coder_A.csv'
pool=read_csv(source)
snapshot=[dict(index=i,**{k:r[k] for k in ('blind_id','topic','title','description','tags','content_type_raw')}) for i,r in enumerate(pool)]
plan=ROOT/'实验方案'/'实验方案'/'单账号探索性筛查方案_v2.md'
if (OUT/'blind_snapshot.json').exists(): raise RuntimeError('Snapshot already frozen')
dump(OUT/'blind_snapshot.json',snapshot)
dump(OUT/'freeze.json',{'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
                       'plan_sha256':hashlib.sha256(plan.read_bytes()).hexdigest(),'n_units':len(pool),
                       'purpose':'single_model_visible_text_prelabel_only','primary_thresholds':{'dominance':.8,'TV':.15,'known':.7,'n':10,'directional_n':6,'anon_gap':.2}})
print('Frozen '+str(len(pool))+' blinded text units before labels')
