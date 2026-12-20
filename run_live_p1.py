"""Run the original dual collector for one real account into an isolated output folder."""
import sys
sys.dont_write_bytecode = True
from datetime import date
from pathlib import Path
from run_p1_validation import collector

if __name__ == '__main__':
    mod = collector()
    dest = Path(__file__).resolve().parent/'outputs'/f'P1_live_{date.today().isoformat()}'
    mod.RAW_DIR = dest/'raw'
    mod.DATA_DIR = dest/'data'
    # The collector uses BASE only for relative display; credentials were already bound above.
    mod.BASE = dest
    sys.argv = [str(Path(__file__)), '--pid','P1','--day','D1','--protocol','dual'] + sys.argv[1:]
    sys.exit(mod.main())
