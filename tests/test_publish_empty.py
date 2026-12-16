from pathlib import Path
import tempfile, sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'HIO4 Studio/kernel'))
from hio4_builder import publish, digest, rollback

state = {'project': {'project_uid': 'demo'}, 'sources': []}
with tempfile.TemporaryDirectory() as td:
    target, stage = Path(td)/'output', Path(td)/'stage'
    def prepare():
        (stage/'mapping').mkdir(parents=True)
        (stage/'mapping/build_manifest.json').write_text('{"project_uid":"demo","files":{}}')
    prepare()
    target.mkdir()
    foreign = target/'.hidden'
    foreign.write_text('keep')
    try:
        publish(state, stage, target)
    except ValueError:
        pass
    else:
        raise AssertionError('unmanaged file overwritten')
    assert foreign.read_text() == 'keep'
    foreign.unlink()
    with patch.object(Path, 'rename', side_effect=PermissionError()):
        try:
            publish(state, stage, target)
        except PermissionError:
            pass
        else:
            raise AssertionError('rename should fail')
    assert target.is_dir() and not any(target.iterdir()) and stage.is_dir()
    assert publish(state, stage, target) == target
    assert (target/'mapping/build_manifest.json').is_file()
    prepare()
    prior=target/'mapping/build_manifest.json'
    for token in (None,'stale'):
        try:publish(state,stage,target,confirmed_manifest=token)
        except ValueError:pass
        else:raise AssertionError('missing or stale confirmation accepted')
        assert prior.exists() and stage.exists()
    previous=target.with_name('output.previous')
    assert publish(state,stage,target,confirmed_manifest=digest(prior))==previous
    prepare()
    original=Path.rename
    def fail_stage(path,dest):
        if path==stage:raise PermissionError()
        return original(path,dest)
    with patch.object(Path,'rename',fail_stage):
        try:publish(state,stage,target,confirmed_manifest=digest(prior))
        except PermissionError:pass
        else:raise AssertionError('stage move should fail')
    assert previous.exists() and prior.exists() and not list(target.parent.glob('output.previous.*'))
    assert publish(state,stage,target,confirmed_manifest=digest(prior))==previous
    assert len(list(target.parent.glob('output.previous.*')))==1
    rollback(state,target)
print('First publish, unmanaged file protection, restore and backup OK')
