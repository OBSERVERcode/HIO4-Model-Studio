from pathlib import Path
import tempfile,sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'HIO4 Studio/kernel'))
import hio4_visual_identity as vi
import hio4_preview_graph as preview

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    preview.CACHE=root/'cache'
    assets=root/'gfx/entities'
    assets.mkdir(parents=True)
    for name in ['a.mesh','b.mesh','one.dds','alias.dds','two.dds']:
        (assets/name).write_bytes(b'different' if name=='two.dds' else b'same')
    (assets/'toy.asset').write_text('''
    entity = { name = "a" pdxmesh = "mesh_a" }
    entity = { name = "b" clone = "a" }
    entity = { name = "c" pdxmesh = "mesh_c" }
    entity = { name = "d" pdxmesh = "mesh_d" }
    entity = { name = "e" pdxmesh = "mesh_e" }
    ''')
    (assets/'toy.gfx').write_text('objectTypes = { '+ ' '.join(
        'pdxmesh = { name = "mesh_%s" file = "gfx/entities/%s.mesh" meshsettings = { name = "toy" texture_diffuse = "%s.dds" } }'
        %(uid,file,image) for uid,file,image in [('a','a','one'),('c','b','alias'),('d','a','two'),('e','a','missing')])+' }')
    state=dict(models=[],families=[],deployments=[],icons=[dict(model_uid='b',family_uid='b')],appearances=[])
    for uid in 'abcdef':
        state['models'].append(dict(model_uid=uid,appearance_uid=uid,family_uid=uid,is_base=True,enabled=True,
            route_uid='role',source_recipe=dict(source_path=tmp,entity='a' if uid=='f' else uid)))
        state['families'].append(dict(family_uid=uid,country_uid='country'))
        state['appearances'].append(dict(appearance_uid=uid))
        state['deployments'].append(dict(model_uid=uid,game_tag='XXX' if uid=='f' else 'YYY'))
    slot=('toy',0)
    with patch.object(vi,'mesh_images',return_value=([(slot,'texture_diffuse','original.dds')],[slot])):
        result=vi.inspect_catalog(state)
        assert vi.reconcile_visuals(state,identities=result)=={'b':'a','c':'a'},result
        assert state['icons']==[dict(model_uid='a',family_uid='a')]
        assert result['e']['missing'] and result['d']['key']!=result['a']['key']
        assert not vi.reconcile_visuals(state)
        assert len(state['models'])==4
print('visual identity OK')
