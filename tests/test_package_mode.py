from pathlib import Path
import tempfile,sys
from unittest.mock import patch
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'HIO4 Studio/kernel'))
from hio4_packaging import package_host
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    host=root/'host'
    stage=root/'stage'
    game=root/'game'
    for folder in (game,host/'gfx/icons',host/'common',stage/'common'):
        folder.mkdir(parents=True)
    (host/'descriptor.mod').write_text('name="Test Host"')
    (host/'gfx/icons/sample.dds').write_bytes(b'test')
    (host/'common/item.txt').write_text('old')
    (stage/'common/item.txt').write_text('new')
    files={'common/item.txt':'generated'}
    options=dict(host_kind='utt',package_mode='patch')
    deps=['Test Host']
    assert package_host({},options,stage,files,deps,[])==(['Test Host'],'')
    assert not (stage/'gfx').exists()
    options['package_mode']='standalone'
    with patch('hio4_packaging.EquipmentHost',return_value=SimpleNamespace(roots=[game,host],game=game,dependency_issues=[])):
        assert package_host({},options,stage,files,deps,[])==([],'')
    assert (stage/'gfx/icons/sample.dds').read_bytes()==b'test'
    assert (stage/'common/item.txt').read_text()=='new'
    assert set(files)=={'common/item.txt','gfx/icons/sample.dds'}
print('Package modes OK')
