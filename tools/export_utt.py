"""Build the bundled UTT project via the same seed/build/publish actions as Studio."""
import argparse, sys, tempfile, shutil, json, hashlib
from pathlib import Path

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'HIO4 Studio/kernel'))
from hio4_bridge import dispatch

def export(destination):
    destination=destination.resolve()
    name='HIO4_UTT_Named'
    mod=destination/name
    if mod.exists() or (destination/(name+'.mod')).exists():
        raise FileExistsError('Choose an empty export directory')
    destination.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=destination) as work:
        db=Path(work)/'project.sqlite'
        def call(action,**query):
            return dispatch(dict(db=str(db),action=action,revision=0,**query))
        call('seed_utt')
        built=call('build')
        call('publish',stage=built['stage'],manifest_hash=built['manifest_hash'])
        target=Path(built['target'])
        manifest=built['manifest']
        rows=json.loads((target/'mapping/model_import.json').read_text('utf8'))['registrations']
        for key,digest in manifest['files'].items():
            f=Path(key)
            if f.parts[0] not in ('gfx','common','interface','localisation','descriptor.mod','thumbnail.png') and f.parts[:2] != ('workshop','images'):continue
            if f.is_absolute() or '..' in f.parts or f.suffix not in ('.txt','.gfx','.asset','.yml','.mod','.png','.jpg','.md'):
                raise ValueError(key)
            source=target/f
            if hashlib.sha256(source.read_bytes()).hexdigest()!=digest:raise ValueError(key)
            (mod/f).parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(source,mod/f)
        descriptor=(mod/'descriptor.mod').read_bytes()
        (destination/(name+'.mod')).write_bytes(descriptor+f'path="mod/{name}"\n'.encode())
        print('Published',len(rows),'registrations,',sum(bool(r['icon']) for r in rows),'icon links')
        print(descriptor.decode('utf8'))
        return rows

if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('destination',type=Path)
    export(args.parse_args().destination)


