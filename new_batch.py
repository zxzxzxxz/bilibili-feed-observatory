"""Create a separate, credential-free working copy for one future P1 observation."""
import shutil, sys
from pathlib import Path
from datetime import datetime
ROOT=Path(__file__).resolve().parent
def prepare():
    dest=ROOT/('new_run_'+datetime.now().strftime('%Y%m%d_%H%M%S'))
    dest.mkdir(exist_ok=False)
    paths=['login_bilibili.py','observe_home.py','run_p1_validation.py','analyze_home.py','refresh_home.py',
           '实验方案/实验方案/collector.py','实验方案/实验方案/首页推荐配对观察_v3.md','实验方案/实验方案/短间隔加测_v3_1.md',
           'outputs/P1_more_rounds_01/four_round_results.json','sites/feed-observatory/dist/index.html',
           'sites/feed-observatory/dist/app.js','sites/feed-observatory/dist/style.css']
    for path in paths:
        target=dest/path
        target.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(ROOT/path,target)
    (dest/'实验方案/实验方案/env').mkdir(exist_ok=False)
    (dest/'.gitignore').write_text('outputs/login/\n实验方案/实验方案/env/\noutputs/P1_home_v3*/\n',encoding='utf8')
    print(dest)
    print('No requests were made. The 2026-12-11 search comparison remains historical.')
    print('Review plan dates and fixed labels in app.js and refresh_home.py before starting.')
if __name__=='__main__':prepare()

