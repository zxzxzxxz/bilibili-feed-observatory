"""Run at the root of the offline handoff. No network or account needed."""
import sys
sys.dont_write_bytecode = True
import csv, io, json, unittest, zipfile
from pathlib import Path
from analyze_home import SITE, SHARE, ROOT, snapshot, build
from refresh_home import publish

def check(test, text):
    if not test:
        raise RuntimeError(text)

def main():
    if not __debug__:
        raise RuntimeError('Use ordinary Python without -O or PYTHONOPTIMIZE.')
    suite=unittest.defaultTestLoader.loadTestsFromNames(
      ['test_home','test_more_rounds','test_screen_v2','test_pipeline'])
    result=unittest.TextTestRunner(verbosity=1).run(suite)
    check(result.testsRun == 38 and result.wasSuccessful(), 'Expected all 38 offline tests to pass.')
    expected=json.loads((ROOT/'reference'/'expected.json').read_text(encoding='utf-8'))
    check(snapshot()==expected, 'Recomputed data differ from the released version. Check input paths and plan files.')
    build(hosted=True)
    publish()
    check((SITE/'data.js').read_text(encoding='utf8')=='window.FEED='+(SHARE/'实验数据.json').read_text(encoding='utf8')+';', 'data.js mismatch')
    with zipfile.ZipFile(SHARE.parent/'茧房观察室_分享包.zip') as archive:
        check(not archive.testzip(),'Corrupted archive')
        rows=list(csv.DictReader(io.StringIO(archive.read('全部时间点.csv').decode('utf-8-sig'))))
        check(len(rows)==86 and sum(r['是否有效']=='是' for r in rows)==80,'CSV pair count mismatch')
        check([sum(int(r[k]) for r in rows) for k in ('原始位','广告','可用')]==[1600,55,1545], 'CSV exposure count mismatch')
        check(json.loads(archive.read('实验数据.json'))==expected,'Shared report mismatch')
    print('PASS | 43 planned, 40 valid, 1600 positions, 55 ads, 1545 usable')
    print('Matched the released dashboard data. Open outputs/茧房观察室/信息茧房观察室.html')
if __name__=='__main__':main()

