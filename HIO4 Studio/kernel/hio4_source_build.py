"""Build selected, resolved visual recipes through the accepted named-chain templates."""
import hashlib
import json
import re
import shutil
import tempfile
from pathlib import Path
from hio4_source_graph import SourceGraph, patch_textures, texture_names, render
from hio4_source_scan import parse, scalar
from hio4_years import service_year


def identifier(value):
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*',value):
        raise ValueError('Invalid semantic identifier: '+value)
    return value


ROUTE_SPECS = {
    'tank': ('medium_tank_chassis', 'medium_tank_chassis_0', 'medium_armor', 'MT'),
    'light_tank': ('light_tank_chassis', 'light_tank_chassis_0', 'light_armor', 'LT'),
    'modern_tank': ('modern_tank_chassis', 'modern_tank_chassis_1', 'modern_armor', 'MBT'),
    'infantry': ('infantry_equipment', 'infantry_equipment_3', 'infantry', 'INF'),
    'helicopter': ('helicopter_equipment', 'helicopter_equipment_1', 'helicopter_brigade', 'H_ATK'),
}
EXISTING_NATIVE = json.loads((Path(__file__).parent/'templates/existing_native_named.json').read_text('utf-8'))
ROUTE_SPECS.update({key:(r['archetype'],r['parent'],r['sprite'],r['position']) for key,r in EXISTING_NATIVE.items()})


# Native chassis, map sprite and minimal design modules from the installed game's
# equipment definitions and stock country history. Output uses the same named chain.
COMPATIBLE_NATIVE = {
    'medium_plane_airframe': ('medium_plane_airframe_0', 'medium_plane', 'BMR', 'medium_bomb_bay', 'engine_1_2x'),
    'large_plane_airframe': ('large_plane_airframe_0', 'heavy_plane', 'STRAT', 'large_bomb_bay', 'engine_2_4x'),
    'small_plane_cas_airframe': ('small_plane_cas_airframe_0', 'light_plane', 'CAS', 'bomb_locks', 'engine_1_1x'),
    'cv_small_plane_cas_airframe': ('cv_small_plane_cas_airframe_0', 'light_plane', 'CVCAS', 'bomb_locks', 'engine_1_1x'),
    'small_plane_naval_bomber_airframe': ('small_plane_naval_bomber_airframe_0', 'light_plane', 'NAV', 'torpedo_mounting', 'engine_1_1x'),
    'cv_small_plane_naval_bomber_airframe': ('cv_small_plane_naval_bomber_airframe_0', 'light_plane', 'CVNAV', 'torpedo_mounting', 'engine_1_1x'),
    'medium_plane_fighter_airframe': ('medium_plane_fighter_airframe_0', 'light_plane', 'HF', 'aircraft_cannon_1_2x', 'engine_1_2x'),
    'medium_plane_scout_plane_airframe': ('medium_plane_scout_plane_airframe_0', 'scout_plane', 'RECCE', 'recon_camera', 'engine_1_2x'),
    'large_plane_maritime_patrol_plane_airframe': ('large_plane_maritime_patrol_plane_airframe_1', 'heavy_plane', 'MPA', 'torpedo_mounting', 'engine_2_4x'),
    'motorized_equipment': ('motorized_equipment_1', 'motorized', 'MRAP', None, None),
    'armored_car_equipment': ('gw_armored_car_equipment', 'armored_car', 'REC', None, None),
    'artillery_equipment': ('artillery_equipment_1', 'artillery', 'FG', None, None),
    'anti_tank_equipment': ('anti_tank_equipment_1', 'anti_tank', 'ATG', None, None),
    'anti_air_equipment': ('anti_air_equipment_1', 'infantry', 'AAA', None, None),
    'rocket_artillery_equipment': ('rocket_artillery_equipment_1', 'artillery', 'RA', None, None),
}
ROUTE_SPECS.update({
    'official_' + archetype: (archetype, parent, sprite, position)
    for archetype, (parent, sprite, position, _, _) in COMPATIBLE_NATIVE.items()
})


def load_probe_templates():
    """Reuse the bundled land/air probe blocks for uncovered official routes."""
    from hio4_builder import LAND_AIR_PROBE, _land_air_72_rows, _legacy_compiler

    rows = _land_air_72_rows()
    registry_path = Path(__file__).resolve().parents[1] / 'shared/official_registry.json'
    registry = json.loads(registry_path.read_text('utf-8'))
    configured = {spec[0] for spec in ROUTE_SPECS.values()}
    compiler = _legacy_compiler()
    equipment = compiler.equipment_blocks(compiler.read_texts(
        sorted((LAND_AIR_PROBE / 'common/units/equipment').glob('*.txt'))))
    effects = compiler.variant_blocks(compiler.read_texts(
        sorted((LAND_AIR_PROBE / 'events').glob('*.txt'))))

    templates = {}
    for definition in registry:
        archetype = definition['name']
        if archetype in configured or archetype not in rows:
            continue
        row = rows[archetype]
        key = row['equipment']
        templates['official_' + archetype] = {
            'archetype': archetype,
            'parent': row['parent'],
            'sprite': row['sprite'],
            'position': definition['code'],
            'stem': key.removesuffix('_equipment'),
            'equipment': equipment[key],
            'effect': effects[key],
        }
    return templates


PROBE_NATIVE = load_probe_templates()
ROUTE_SPECS.update({
    key: (template['archetype'], template['parent'], template['sprite'], template['position'])
    for key, template in PROBE_NATIVE.items()
})
ROUTE_BY_ARCHETYPE = {spec[0]: route for route, spec in ROUTE_SPECS.items()}
ROUTE_BY_PARENT = {spec[1]: route for route, spec in ROUTE_SPECS.items()}


SOURCE_TYPE_ALIASES = {
    'small_plane_fighter_airframe': 'small_plane_airframe',
    'cv_small_plane_fighter_airframe': 'cv_small_plane_airframe',
    'fighter_equipment': 'small_plane_airframe',
    'cv_fighter_equipment': 'cv_small_plane_airframe',
}


def route_for_equipment(equipment, discovered=None):
    if not isinstance(equipment, str):
        return None
    key = equipment.lower()
    archetype = re.sub(r'_\d+$', '', key)
    return (ROUTE_BY_ARCHETYPE.get(key) or ROUTE_BY_PARENT.get(key)
            or ROUTE_BY_ARCHETYPE.get(SOURCE_TYPE_ALIASES.get(archetype, archetype))
            or (discovered or {}).get(key))


def named_template(archetype, parent, sprite, modules, inherit):
    stem = 'HIO4NativeTemplate'
    slots = ' module_slots = inherit' if inherit else ''
    assignments = ' '.join(f'{identifier(slot)} = {identifier(module)}' for slot, module in modules.items())
    module_effect = f' modules = {{ {assignments} }}' if assignments else ''
    return {
        'stem': stem,
        'sprite': sprite,
        'equipment': (
            f'{stem}_equipment = {{ archetype = {archetype} parent = {parent}{slots} '
            f'visual_level = 1 variant_name = {stem}_variant_name derived_variant_name = {stem}_variant_name '
            'active = no year = 1945 priority = -1 is_buildable = no is_convertable = no '
            'can_be_produced = { always = no } }'
        ),
        'effect': (
            f'create_equipment_variant = {{ name = "" type = {stem}_equipment allow_without_tech = yes '
            f'model = "{stem}_entity" obsolete = no{module_effect} }}'
        ),
    }


def route_templates():
    templates = json.loads((Path(__file__).parent/'templates/standard_named.json').read_text('utf-8'))
    templates.update(EXISTING_NATIVE)
    templates.update(PROBE_NATIVE)
    for archetype, (parent, sprite, position, weapon, engine) in COMPATIBLE_NATIVE.items():
        modules = {'fixed_main_weapon_slot': weapon, 'engine_type_slot': engine} if weapon else {}
        templates['official_' + archetype] = named_template(archetype, parent, sprite, modules, bool(weapon))
    # Parent/type/module keys checked against local vanilla tank_chassis and 00_tank_modules.
    for key in ('light_tank', 'modern_tank'):
        archetype, parent, sprite, _ = ROUTE_SPECS[key]
        base = templates['tank']
        equipment = base['equipment'].replace('medium_tank_chassis_0', parent).replace('archetype = medium_tank_chassis', 'archetype = '+archetype)
        effect = base['effect']
        if key == 'light_tank':
            effect = effect.replace('tank_medium_cannon', 'tank_small_cannon').replace('tank_medium_one_man_tank_turret', 'tank_light_one_man_tank_turret')
        templates[key] = dict(base, equipment=equipment, effect=effect, sprite=sprite)
    return templates


def binding_spec(binding):
    key = binding.get('route')
    if key in ROUTE_SPECS:
        return ROUTE_SPECS[key]
    config = binding.get('template')
    if isinstance(config, dict) and config.get('archetype') and key == 'custom_' + config['archetype']:
        return tuple(identifier(config[field]) for field in ('archetype', 'parent', 'sprite', 'position'))
    raise ValueError('装备绑定不受支持：' + str(key))


def project_binding(route):
    archetype = route.get('archetype')
    key = ROUTE_BY_ARCHETYPE.get(archetype)
    binding = {'route': key or 'unsupported:' + str(archetype), 'route_uid': route['route_uid']}
    if not key and (template := route.get('named_template')):
        binding.update(route='custom_' + archetype, template={**template, 'position': route['code']})
    return binding


def compile_named_binding(binding):
    archetype, parent, sprite, _ = binding_spec(binding)
    config = binding['template']
    return named_template(archetype, parent, sprite, config['modules'], config['module_slots'])


def model_bindings(model):
    bindings = model.get('equipment_bindings')
    if bindings is None:
        bindings = [{'route': model.get('route')}]
    if not bindings:
        raise ValueError('至少选择一条装备绑定')
    routes = [b.get('route') for b in bindings]
    if len(set(routes)) != len(routes):
        raise ValueError('装备绑定重复')
    for binding in bindings:
        binding_spec(binding)
    return bindings


def build_sources(q, *, graphs=None, index_path=None):
    output = Path(q['output_dir']).resolve()
    if not str(output.resolve()).isascii():raise ValueError("Mod output path must contain ASCII characters only")
    roots = [Path(p).resolve() for p in q.get('dependency_roots',[])] + [Path(q['source_path']).resolve()]
    for m in q['models']:
        roots.extend(Path(p).resolve() for p in m.get('dependency_roots',[]))
        if m.get('source_path'):roots.append(Path(m['source_path']).resolve())
    if any(output == r or output.is_relative_to(r) for r in roots):
        raise ValueError('Output cannot be inside a source directory')
    if output.exists() and any(output.iterdir()):
        raise ValueError('Output directory must be empty; previous test builds are preserved')
    wrappers = {output.parent/(s+'.cmd'):'@echo off\r\ncall "%~dp0mod\\'+s+'.cmd"\r\nexit /b %errorlevel%\r\n' for s in ('install','uninstall')} if output.name.lower()=='mod' else {}
    for path,content in wrappers.items():
        if path.exists() and path.read_text('utf-8').replace('\r\n','\n') != content.replace('\r\n','\n'):
            raise ValueError('Package launcher already exists: '+str(path))
    models = q['models']
    if not models:
        raise ValueError('No models selected')
    stems, levels = set(), set()
    for m in models:
        identifier(m['stem'])
        bindings = model_bindings(m)
        aliases = set(m.get('import_aliases', ())) if 'import_aliases' in m else {
            f'{binding_spec(b)[2]}_{m["visual_level"]}_entity' for b in bindings if not m.get('appearance_only')}
        if m['stem'] in stems or aliases & levels:
            raise ValueError('Duplicate stem or sprite/visual level alias')
        service_year(m)
        if not isinstance(m['visual_level'],int) or m['visual_level']<=0:
            raise ValueError('Invalid visual level')
        stems.add(m['stem']);levels.update(aliases)
    if graphs is None:
        graphs={}
    def graph_for(m):
        key=(m.get('source_path',q['source_path']),tuple(m.get('dependency_roots',q.get('dependency_roots',[]))))
        if key not in graphs:graphs[key]=SourceGraph(key[0],key[1],index_path=index_path)
        return graphs[key]
    resolutions, by_id = [], {}
    for m in models:
        graph=graph_for(m)
        if m.get('reuse'):
            if m['reuse'] not in by_id:
                raise ValueError('Reuse target must precede this model')
            r = dict(by_id[m['reuse']], reused_from=m['reuse'])
        else:
            r = graph.resolve(m)
        resolutions.append(r);by_id[m['stem']] = r
    blocked = [dict(stem=m['stem'],issues=r['unresolved']) for m,r in zip(models,resolutions) if r['unresolved']]
    if blocked:
        return {'status':'blocked','blocked':blocked,'parse_errors':graph.errors,'output_dir':None}
    templates = route_templates()
    title = q.get('name','HIO4 source import')
    if any(c in title for c in '\r\n"%&|<>'):
        raise ValueError('Invalid package title')
    recipient = identifier(q.get('recipient','USA'))
    registration = identifier(q.get('registration_name','HIO4_TEST01_SIX_MODES'))
    project_marker = q.get('project_marker','hio4-test01-six-modes')
    if not re.fullmatch(r'[A-Za-z0-9_-]+',project_marker):
        raise ValueError('Invalid package ownership marker')
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='hio4_resolved_',dir=output.parent) as temporary:
        stage = Path(temporary)/'mod';stage.mkdir()
        def write(rel,text,bom=False):
            p=stage/rel;p.parent.mkdir(parents=True,exist_ok=True)
            p.write_text(text,encoding='utf-8-sig' if bom else 'utf-8')
        equipments=[];events=[];namespaces=[];event_ids=[];manifest=[];family_stems={}
        split_models = q.get('split_models', False)
        visual_alias_files = []
        for ordinal,(m,r) in enumerate(zip(models,resolutions),1):
            graph=graph_for(m)
            stem=m['stem'];level=m['visual_level'];bindings=model_bindings(m)
            family_key=(m.get('author','GEO'),m['country'],stem[0],m['position'],m['family'])
            family_stem=stem if split_models else family_stems.setdefault(family_key,stem)
            symbols={};filemap={};copied=[]
            if m.get('reuse'):
                entities='entity = { name = "'+stem+'_entity" clone = "'+m['reuse']+'_entity" }\n'
                meshes=''
            else:
                resource_id='h4_'+hashlib.blake2s(stem.encode('ascii'),digest_size=6).hexdigest()
                for kind in ('entity','pdxmesh','animation'):
                    defs=[d for d in r['declarations'] if d['kind']==kind]
                    for i,d in enumerate(defs):
                        suffix={'entity':'entity','pdxmesh':'mesh','animation':'animation'}[kind]
                        symbol=stem+('_' if i==0 else '_part'+str(i)+'_')+suffix
                        if len(symbol) >= 64:
                            symbol=f'{resource_id}_{suffix}{i}'
                        symbols[(kind,d['name'])]=symbol
                # The selected root remains the public entity regardless of traversal.
                symbols[('entity',m['entity'])]=stem+'_entity'
                folder=Path('gfx/models/units')/m.get('author','GEO')/m['stem'][0]/m['position']/m['position']/m['family']/stem
                if not all(re.fullmatch(r'[A-Za-z0-9_]+',v) for v in (m.get('author','GEO'),m['position'],m['family'])):
                    raise ValueError('Unsafe physical folder component')
                for i,info in enumerate(r['files']):
                    ext=Path(info['path']).suffix.lower()
                    # The game can resolve textures by basename across folders, so the short names must still be unique.
                    filename=f'{resource_id}_{i + 1:03d}{ext}'
                    target=folder/filename
                    filemap[info['path']]=target.as_posix()
                for info in r['files']:
                    p=Path(info['path']);data=p.read_bytes();target=filemap[str(p)]
                    if p.suffix.lower()=='.mesh':
                        mapping={raw:Path(filemap[graph.file(raw,info['relative'])['path']]).name for raw in texture_names(data)}
                        data=patch_textures(data,mapping)
                    dest=stage/target;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
                    copied.append({'source':str(p),'output':target,'sha256':hashlib.sha256(data).hexdigest()})
                def emit(d):
                    mesh_context=scalar(d['nodes'],'file') if d['kind']=='pdxmesh' else None
                    context=graph.file(mesh_context,d['relative'])['relative'] if mesh_context else d['relative']
                    def node_text(n,parent=None):
                        key,val=n['key'],n['value']
                        if isinstance(val,list):
                            return (key+' = ' if key else '')+'{\n'+'\n'.join(node_text(x,key) for x in val)+'\n}'
                        new=val
                        if key=='name' and parent==d['kind']:
                            new=symbols[(d['kind'],d['name'])]
                        elif key=='pdxmesh':new=symbols[('pdxmesh',val)]
                        elif key=='type' and parent=='animation' and d['kind']=='pdxmesh':new=symbols[('animation',val)]
                        elif parent=='attach' and key!='name':new=symbols[('entity',val)]
                        elif key in ('file','texturefile','texture_diffuse','texture_normal','texture_specular'):
                            src=graph.file(val,d['relative'] if key=='file' else context)['path']
                            new=filemap[src]
                            if key.startswith('texture_') or (key=='file' and d['kind']=='animation'):
                                new=Path(new).name
                        if new==val:return n['code']
                        return key+' '+(n['op'] or '=')+' '+json.dumps(new)
                    return d['kind']+' = {\n'+'\n'.join(node_text(n,d['kind']) for n in d['nodes'])+'\n}'
                entities='\n'.join(emit(d) for d in r['declarations'] if d['kind']=='entity')
                meshes='\n'.join(emit(d) for d in r['declarations'] if d['kind']=='pdxmesh')
                animations='\n'.join(emit(d) for d in r['declarations'] if d['kind']=='animation')
                if animations:write((folder/(resource_id+'_anim.asset')).as_posix(),animations+'\n')
            aliases=[]
            alias_entities=[]
            aliases_to_write = m.get('import_aliases') if 'import_aliases' in m else [
                f'{binding_spec(binding)[2]}_{level}_entity'
                for binding in (() if m.get('appearance_only') else bindings)]
            for alias in aliases_to_write:
                if alias in aliases:continue
                aliases.append(alias)
                alias_entities.append('entity = { name = "'+alias+'" clone = "'+stem+'_entity" }\n')
            if split_models and aliases:
                alias_path = 'gfx/entities/zz_hio4_visual_'+stem
                if 'import_aliases' in m:
                    alias_path += '_' + recipient
                alias_path += '.asset'
                write(alias_path, ''.join(alias_entities))
                visual_alias_files.append(alias_path)
            else:
                entities += '\n' + '\n'.join(alias_entities)
            entity_path='gfx/entities/'+family_stem+'.asset'
            previous=(stage/entity_path).read_text('utf-8') if (stage/entity_path).exists() else ''
            write(entity_path,previous+'\n'+entities)
            if meshes:
                mesh_path='gfx/entities/'+family_stem+'.gfx'
                previous=(stage/mesh_path).read_text('utf-8') if (stage/mesh_path).exists() else ''
                write(mesh_path,previous+'\nobjectTypes = {\n'+meshes+'\n}\n')
            model_audit = {'stem':stem,'entity':m['entity'],'mode':m.get('mode','base'),
                           'visual_alias':aliases[0] if aliases else None,
                           'visual_aliases':aliases,'equipment_bindings':bindings,
                           'first_service_year':service_year(m),'files':copied,
                           'runtime_dependencies':r['runtime_dependencies'],
                           'effective_declarations':len(r['declarations']),'reuse':m.get('reuse')}
            if m.get('appearance_only'):
                manifest.append(dict(model_audit, equipment_ids=[], appearance_only=True))
                continue
            effects=[];binding_stems=[]
            for binding in bindings:
                route=templates.get(binding['route']) or compile_named_binding(binding)
                bound_stem=stem+'_'+binding_spec(binding)[3] if len(bindings)>1 else stem
                binding_stems.append(bound_stem)
                equipment=route['equipment'].replace(route['stem'],bound_stem)
                equipment=re.sub(r'\bvisual_level\s*=\s*\d+', 'visual_level = '+str(level),equipment)
                equipment=re.sub(r'\byear\s*=\s*\d+', 'year = '+str(service_year(m)),equipment)
                equipments.append(equipment)
                effect=route['effect'].replace(route['stem'],bound_stem)
                effect=effect.replace('model = "'+bound_stem+'_entity"', 'model = "'+stem+'_entity"')
                icon = m.get('variant_icons', {}).get(binding['route'])
                if icon:
                    if not re.fullmatch(r'GFX_[A-Za-z0-9_]+', icon):
                        raise ValueError('Invalid generated equipment icon key: '+icon)
                    model_field = 'model = "'+stem+'_entity"'
                    if effect.count(model_field) != 1:
                        raise ValueError('Cannot attach icon to model in equipment template')
                    effect = effect.replace(model_field, model_field+' icon = "'+icon+'"', 1)
                effects.append(effect)
            effect='\n'.join(effects)
            ns=identifier(q.get('namespace_prefix','hio4import'))+'case'+str(ordinal)
            event=templates['event_wrapper'].replace(templates['wrapper_effect'],effect)
            event=event.replace('geousasherman',ns).replace('original_tag = USA','original_tag = '+recipient)
            if recipient=='GEN':event=event.replace('is_ai = no original_tag = GEN','')
            namespaces.append('add_namespace = '+ns);events.append(event);event_ids.append(ns+'.1')
            for lang in ('english','simp_chinese'):
                name=m.get('name_zh',m['name_en']) if lang=='simp_chinese' else m['name_en']
                from hio4_symbols import localized_name
                display = localized_name({**m, 'name_zh': name} if lang == 'simp_chinese' else m,
                                         m['country'], 'zh' if lang == 'simp_chinese' else 'en',
                                         year=service_year(m), options=q.get('model_import'))
                if any(c in display for c in '\r\n"'):raise ValueError('Invalid display name')
                keys=[stem+'_entity']+[k for bs in binding_stems for k in [bs+'_variant_name',bs+'_equipment',bs+'_equipment_short',recipient+'_'+bs+'_equipment',recipient+'_'+bs+'_variant_name']]
                write('localisation/replace/'+stem+'_l_'+lang+'.yml','l_'+lang+':\n'+''.join(' '+k+':0 "'+display+'"\n' for k in keys),True)
            manifest.append(dict(model_audit, equipment_ids=[s+'_equipment' for s in binding_stems]))
        if event_ids:
            write('common/units/equipment/zz_'+recipient+'_equipment.txt','equipments = {\n'+'\n'.join(equipments)+'\n}\n')
            write('events/'+recipient+'_events.txt','\n'.join(namespaces+events)+'\n')
            startup='on_actions = { on_startup = { effect = { every_country = { limit = { is_ai = no original_tag = '+recipient+' } '
            if recipient=='GEN':startup='on_actions = { on_startup = { effect = { every_country = { '
            startup+=' '.join('country_event = { id = '+eid+' }' for eid in event_ids)+' } } } }\n'
            write('common/on_actions/'+recipient+'_on_actions.txt',startup)
        from hio4_named_routes import descriptor_dependencies
        dependencies = descriptor_dependencies(binding for model in models for binding in model_bindings(model))
        write('descriptor.mod','version="1.0"\nname="'+title+'"\ntags={ "Graphics" "Military" }\nsupported_version="1.20.*"\n'+dependencies)
        for script in ('install','uninstall'):
            text=templates[script].replace('T3640_GEO_USA_MBT_M1A2_ABRAMS',registration).replace('6d668b71-612d-41d0-81fb-46e2ade36400',project_marker).replace('M1A2 Hierarchy Test',title)
            write(script+'.cmd',text)
        audit={'schema':'hio4.source-build.v1','status':'static_generated_runtime_pending','models':manifest,'event_ids':event_ids,'parse_diagnostics':graph.errors,
               'resource_resolution_notes':graph.resolution_notes,'installed_content':graph.mounted_content}
        if split_models:
            audit['visual_alias_files'] = visual_alias_files
        write('build_manifest.json',json.dumps(audit,ensure_ascii=False,indent=2))
        # Parse every emitted declaration; geometry was checked record-by-record above.
        for p in stage.rglob('*'):
            if p.suffix in ('.asset','.gfx','.txt'):
                parse(p.read_text('utf-8-sig'))
        # Refuse publication if a physical dependency was left pointing at the source tree.
        for info in manifest:
            for f in info['files']:
                if not (stage/f['output']).is_file():raise ValueError('Missing output resource')
        if output.exists():
            # Only an empty directory is allowed, checked before and again here.
            if any(output.iterdir()):raise ValueError('Output changed during build')
            output.rmdir()
        shutil.copytree(stage,output)
    for path,content in wrappers.items():
        path.write_bytes(content.encode('utf-8'))
    return dict(audit,output_dir=str(output))
