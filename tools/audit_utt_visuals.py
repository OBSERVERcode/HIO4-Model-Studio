from pathlib import Path
from collections import defaultdict
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'HIO4 Studio/kernel'))
from hio4_visual_identity import inspect_catalog

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description='Read-only UTT appearance audit by SHA-256, with material overrides')
    parser.add_argument('catalog', type=Path)
    parser.add_argument('utt', type=Path)
    parser.add_argument('game', type=Path)
    args=parser.parse_args()
    state=json.loads(args.catalog.read_text('utf-8-sig'))
    data=inspect_catalog(state,args.utt.resolve(),args.game.resolve())
    groups=defaultdict(list)
    for m in state['models']:
        uid=m['model_uid']
        a=data[uid]
        if a.get('images') and not a.get('missing'):
            groups[m['recipient_tag'],m['route_uid'],a['key']].append(uid)
    print(json.dumps(dict(files=data,duplicates=[g for g in groups.values() if len(g)>1]),indent=2))
