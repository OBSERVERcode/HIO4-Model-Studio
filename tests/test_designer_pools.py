from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'HIO4 Studio/kernel'))
from hio4_utt_routes import gallery_scopes,native_gallery
for family in ('light_tank_chassis','modern_tank_chassis','small_plane_airframe','heavy_mechanized_equipment'):
    host=family+'_5'
    roles={host:(host,family)}
    main=dict(t='USA',h=host,grant=host,main=True,icon='a.dds',production_gfx='GFX_USA_'+host+'_medium')
    extra=dict(main,grant=family+'_hm6010',main=False,icon='b.dds')
    rows=[main,extra]
    matches=gallery_scopes(rows,roles)
    for t in ('USA','default'):
        for suffix in ('','_0','_3','_5','_10'):
            assert matches(t,family+suffix)
    assert not matches('GER',host) and not matches('USA',family+'_other_5')
    assert native_gallery(rows)=={'GFX_USA_'+extra['grant']+'_medium':'b.dds'}
    assert main['gallery_gfx']==main['production_gfx']
    try:native_gallery([extra,dict(extra,icon='duplicate.dds')])
    except ValueError:pass
    else:raise AssertionError('conflicting helper')
print('Native national sprites and cross-tier scopes OK')
