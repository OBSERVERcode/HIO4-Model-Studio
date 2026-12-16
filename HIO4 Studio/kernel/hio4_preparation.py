from hio4_portable import storage_dumps, storage_loads
"""Persistent import workspace, isolated from authoritative project until merge."""
import copy
import os
import json
import uuid
import shutil
from pathlib import Path
from hio4_core import load, save, validate, new_uid, IDS
from hio4_source_catalog import catalog_source, apply_attach_policy
from hio4_source_graph import SourceGraph
from hio4_source_build import binding_spec, model_bindings, project_binding, route_for_equipment
from hio4_bindings import sync_bindings
from hio4_host_profiles import effective_routes, roles_by_id
from hio4_source_icons import DesignerIconRegistrar, select_designer_icon


def source_index_path():
    data = Path(os.environ.get('HIO4_STUDIO_DATA', Path(__file__).resolve().parents[1] / 'data'))
    return data / 'source_declarations_v1.sqlite'


def compact_inventory(inventory):
    # The builder resolves source_recipe again. Avoid round-tripping bulky,
    # read-only installation paths and runtime dependency records on every edit.
    result = {key: value for key, value in inventory.items()
              if key not in ('runtime_dependencies', 'attached_to', 'physical_files')}
    result['physical_files'] = [
        {key: file[key] for key in ('relative', 'layer') if key in file}
        for file in inventory.get('physical_files', [])
    ]
    return result


def catalog_summary(catalog):
    if catalog is None:
        return None
    return {key: value for key, value in catalog.items()
            if key not in ('rows', 'resolution_notes')}


def route_source_roots(db):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='preparation'").fetchone():
        return []
    row = db.execute('SELECT payload FROM preparation WHERE id=1').fetchone()
    if not row:
        return []
    sources = storage_loads(row[0])['state']['models']
    return list(dict.fromkeys(path for model in sources if not model.get('deleted')
                              for path in [*model['source_recipe'].get('dependency_roots', []), model['source_recipe']['source_path']]))


def preparation_routes(routes, project=None):
    tiers={}
    if (project or {}).get("model_import",{}).get("host_kind")=="utt":
        tiers=json.loads((Path(__file__).resolve().parents[1]/"shared/utt_positions.json").read_text("utf8"))
    by_key, discovered = {}, {}
    for route in routes:
        binding = project_binding(route)
        if binding['route'].startswith('unsupported:'):
            continue
        group=by_key.setdefault(binding['route'], [])
        if not (route.get('official_catalog_key') and any(
                other.get('official_catalog_key') and other['archetype']==route['archetype'] for other in group)):
            group.append(route)
        template = binding.get('template') or {}
        keys = [*template.get('equipment_types',[]), template.get('archetype'), template.get('parent')]
        keys += [tier.get('equipment') for tier in tiers.get(route.get('archetype'),{}).get('tiers',[])]
        for key in keys:
            if key:discovered[key.lower()] = binding['route']
    if tiers:
        from hio4_host_profiles import PROFILES
        for key,family in PROFILES['utt']['tier_aliases'].items():
            for route in routes:
                if route.get('archetype')==family:
                    discovered[key]=project_binding(route)['route']
                    break
    return by_key, discovered


def routes_from_evidence(memberships, by_key, discovered):
    matched = {}
    for evidence in memberships:
        types = [evidence['equipment']] if evidence.get('equipment') else evidence.get('equipment_candidates', [])
        routes = {route_for_equipment(key, discovered) for key in types}
        if len(routes) == 1 and (key := next(iter(routes))):
            matched.update((route['route_uid'], route) for route in by_key.get(key, ()))
    return list(matched.values())


def scan_new_positions(catalog, query, project=None):
    keys = {evidence['equipment'] for item in catalog['rows'] for evidence in item['memberships']
            if evidence.get('equipment') and not route_for_equipment(evidence['equipment'])}
    if not keys:
        return []
    from hio4_named_routes import NamedRouteDiscovery
    discovery = NamedRouteDiscovery([*query.get('dependency_roots', []), query['source_path']])
    host = None
    if project and project.get('model_import') is not None and project.get('game_root'):
        from hio4_model_import import EquipmentHost, import_settings
        host = EquipmentHost(project['game_root'], import_settings(project['model_import']))
    archetypes = {}
    for key in sorted(keys):
        if family := (host.family_for(key) if host else None) or discovery.family_for(key):
            concrete = archetypes.setdefault(family, [])
            if key != family:
                concrete.append(key)
    reports = []
    for family, known in sorted(archetypes.items()):
        parent = known[0] if len(known) == 1 else None
        report = host.model_binding(family, parent) if host else None
        reports.append(report or discovery.discover(family, parent))
    return reports


def pending_view(state, main):
    view=copy.deepcopy(state)
    view['models']=[m for m in view['models'] if not m.get('deleted')]
    families={f['family_uid']:copy.deepcopy(f) for f in main['families'] if not f.get('deleted')}
    bases={m['family_uid']:m for m in main['models'] if m.get('is_base') and not m.get('deleted')}
    for m in view['models']:
        if m.get('deleted') or m.get('target_family_uid') or m.get('family_mode')=='existing':continue
        f=copy.deepcopy(m['pending_family']);f.update(name_en=m['name_en'],name_zh=m.get('name_zh',''))
        for k in ('reality_role','route_uid','route_uids','major_class','subrange'):
            if k in m:f[k]=copy.deepcopy(m[k])
        families[f['family_uid']]=f;bases[f['family_uid']]=m
    view['families']=[]
    for model in view['models']:
        target=model.get('target_family_uid');fid=target or model['pending_family']['family_uid']
        family=families.get(fid) or (model['pending_family'] if not target or model.get('deleted') else None)
        if not family:raise ValueError('目标家族不存在，请重新选择')
        model['family_uid']=fid;model['is_base']=not bool(target or model.get('family_mode')=='existing')
        if target:
            base=bases.get(fid,{})
            for k in ('reality_role','route_uid','route_uids','major_class','subrange'):
                if k in base or k in family:model[k]=copy.deepcopy(base.get(k,family.get(k)))
        if not any(f['family_uid']==fid for f in view['families']):view['families'].append(copy.deepcopy(family))
    sync_bindings(view)
    from hio4_variant_names import sync_variant_names
    return sync_variant_names(view)


def refresh_profile(project, main):
    for key in ('model_import','role_links','reality_catalog','reality_position_overrides','deleted_reality_ids'):
        if key in main['project']:
            project[key]=copy.deepcopy(main['project'][key])
        else:project.pop(key,None)


def infer_preparation_defaults(state):
    generic=next((c for c in state['countries'] if c['source_tag']=='GEN'),None)
    roles=list(roles_by_id(state['project']).values())
    deleted=state['project'].get('deleted_reality_ids',[])
    routes=effective_routes(state)
    by_id={r['route_uid']:r for r in routes}
    by_key, discovered = preparation_routes(routes,state['project'])
    for m in state['models']:
        f=m.get('pending_family',{})
        memberships = m.get('source_inventory', {}).get('memberships', [])
        if generic and not f.get('country_uid') and (not memberships or all(e.get('country') in (None, 'default') for e in memberships)):
            f['country_uid']=generic['country_uid'];m['recipient_tag']='GEN'
        if discovered and not m.get('route_uid') and not m.get('reality_role'):
            matches = routes_from_evidence(memberships, by_key, discovered)
            if len({route['archetype'] for route in matches}) == 1:
                route = matches[0]
                m.update(route_uid=route['route_uid'], route_uids=[route['route_uid']])
                f.update(major_class=route['major_class'], subrange=route['subrange'])
        if not m.get('route_uid') or m.get('reality_role') or m.get('routes_unlocked'):
            continue
        initial=list(dict.fromkeys(m.get('route_uids') or [m['route_uid']]))
        m.setdefault('reference_game_positions',list(dict.fromkeys(
            by_id[uid]['archetype'] for uid in initial if uid in by_id)))
        groups=[set(by_id.get(uid,{}).get('reality_roles',[])) for uid in initial]
        # Never narrow a proven multi-position registration on ambiguous evidence.
        common=set.intersection(*groups) if groups else set()
        mapped=common or set().union(*groups)
        candidates=[r for r in roles if r['id'] in mapped and r['id'] not in deleted]
        m['reality_candidates']=[r['id'] for r in candidates]
        if len(candidates)==1 and common:
            role=candidates[0]
            m.update(reality_role=role['id'],reality_major=role['major'],reality_group=role.get('group',''),
                     role_origin='local')
            m['route_uids']=[r['route_uid'] for r in routes if role['id'] in r['reality_roles']]


def clear_owned_files(db, draft, main):
    # Only delete recorded, app-owned staging folders; never a source Mod folder.
    base=(Path(db.execute('PRAGMA database_list').fetchone()[2]).parent/'selected_files').resolve()
    protected=json.dumps(main,ensure_ascii=False)
    for row in db.execute('SELECT before_json,after_json FROM changes'):protected+=''.join(row)
    removed=[]
    for source in draft['state']['sources']:
        raw=Path(source['root_path']);path=raw.resolve()
        if path.parent!=base or raw.is_symlink() or raw.is_junction():continue
        try:uuid.UUID(path.name)
        except ValueError:continue
        if str(path) in protected or str(path).replace('\\','\\\\') in protected or path.as_posix() in protected:continue
        if path.is_dir():shutil.rmtree(path);removed.append(str(path))
    return removed

def read(db, main):
    db.execute('CREATE TABLE IF NOT EXISTS preparation (id INTEGER PRIMARY KEY, payload TEXT NOT NULL)')
    row = db.execute('SELECT payload FROM preparation WHERE id=1').fetchone()
    if row:
        draft = storage_loads(row[0])
        from hio4_game_install import apply_game_default
        apply_game_default(draft['state'])
        draft['state']['routes']=copy.deepcopy(main['routes'])
        refresh_profile(draft['state']['project'],main)
        for model in draft['state']['models']:
            if not model.get('pending_family'):
                model['pending_family']=copy.deepcopy(next(f for f in draft['state']['families'] if f['family_uid']==model['family_uid']))
            model['family_uid']=''
        draft['state']['families']=[]
        infer_preparation_defaults(draft['state'])
        sync_bindings(draft['state'])
        # Upgrade classification without overwriting previously saved user selections.
        apply_attach_policy([m['source_inventory'] for m in draft['state']['models']], (draft.get('catalog') or {}).get('edges', []))
        for model in draft['state']['models']:
            model['source_inventory'] = compact_inventory(model['source_inventory'])
        draft['catalog'] = catalog_summary(draft.get('catalog'))
        return draft
    state = copy.deepcopy(main)
    for key in ('models','families','appearances','resources','attachments','icons','sources','deployments'):
        state[key] = []
    return dict(state=state, revision=0, catalog=None)


def write(db, data, expected):
    row = db.execute('SELECT payload FROM preparation WHERE id=1').fetchone()
    if (storage_loads(row[0])['revision'] if row else 0) != expected:
        raise ValueError('预备导入已变化，请刷新后重试')
    data['revision'] = expected + 1
    with db:
        db.execute('INSERT OR REPLACE INTO preparation VALUES(1,?)', (storage_dumps(data,ensure_ascii=False),))
    return data


def dispatch_preparation(db, q):
    main = load(db)
    draft = read(db, main)
    action = q['action']
    if action == 'preparation_load':
        return draft
    if q.get('preparation_revision') != draft['revision']:
        raise ValueError('预备导入已变化，请刷新后重试')
    if action == 'preparation_recheck':
        roots=q.get('dependency_roots') or [draft['state']['project'].get('game_root') or main['project'].get('game_root')]
        roots=[str(Path(p).resolve()) for p in roots if p]
        if not roots:raise ValueError('请先选择游戏本体依赖目录，再重新检查')
        if any(not Path(p).is_dir() for p in roots):raise ValueError('游戏本体依赖目录不存在')
        graphs={};resolved=0
        for m in draft['state']['models']:
            if m.get('deleted'):continue
            recipe=m['source_recipe'];deps=list(dict.fromkeys(recipe.get('dependency_roots',[])+roots))
            key=(recipe['source_path'],tuple(deps))
            if key not in graphs:graphs[key]=SourceGraph(key[0],list(key[1]), index_path=source_index_path())
            result=graphs[key].resolve({'entity':recipe['entity'],**({'mesh':m['source_mesh_override']} if m.get('source_mesh_override') else {})}, include_declarations=False)
            old_status=m['source_inventory']['status'];recipe['dependency_roots']=deps
            m['source_inventory'] = compact_inventory({
                **m['source_inventory'], 'status': result['status'], 'issues': result['unresolved'],
                'physical_files': result['files'],
            })
            if result['status']=='resolved':
                resolved+=1
                if old_status!='resolved' and not m['source_inventory'].get('requires_attach_choice') and m.get('attach_import_mode') not in ('dependency','children'):m['import_selected']=True
            else:m['import_selected']=False
        draft['state']['project']['game_root']=roots[0]
        draft['recheck_summary']={'resolved':resolved,'total':sum(not m.get('deleted') for m in draft['state']['models'])}
        return write(db,draft,q['preparation_revision'])
    if action == 'preparation_scan':
        if draft['state']['models']:
            raise ValueError('请先合并或清空当前预备区，再扫描下一批')
        query = dict(q)
        if q.get('source_files'):
            paths=[Path(p).resolve() for p in q['source_files'] if str(p).strip()]
            if not paths or any(not p.is_file() for p in paths):raise ValueError('请选择存在的声明、网格、贴图或动画文件')
            allowed={'.asset','.gfx','.mesh','.dds','.tga','.anim','.txt'}
            if any(p.suffix.lower() not in allowed for p in paths):raise ValueError('逐项导入仅支持 asset/gfx/mesh/dds/tga/anim')
            library=Path(db.execute('PRAGMA database_list').fetchone()[2]).parent/'selected_files'/new_uid()
            for p in paths:
                parts=list(p.parts);indices=[i for i,v in enumerate(parts) if v.lower()=='gfx']
                rel=Path(*parts[indices[-1]:]) if indices else Path('gfx/entities' if p.suffix.lower() in ('.asset','.gfx') else 'gfx/models/units/imported')/p.name
                target=library/rel
                if target.exists() and target.read_bytes()!=p.read_bytes():raise ValueError('所选文件路径冲突: '+str(rel))
                target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
            query['source_path']=str(library)
        if not query.get('source_path'):raise ValueError('请选择来源目录或文件')
        query['country']=None
        game_root=draft['state']['project'].get('game_root') or main['project'].get('game_root')
        from hio4_asset_resources import local_workshop_dependencies
        source_root = Path(query['source_path']).resolve()
        base = Path(game_root).resolve() if game_root else None
        explicit = [Path(root).resolve() for root in query.get('dependency_roots', [])]
        mounted_base = base if not explicit or base in explicit else None
        host_dependencies = []
        if base and (settings := main['project'].get('model_import')) is not None:
            from hio4_model_import import EquipmentHost, import_settings
            host = EquipmentHost(base, import_settings(settings))
            host_dependencies = host.roots[1:]
        roots = list(dict.fromkeys([*host_dependencies, *explicit]))
        roots = [root for root in roots if root not in (mounted_base, source_root)]
        declared, dependency_issues = local_workshop_dependencies(source_root, game_root, roots)
        query['dependency_roots'] = [str(root) for root in dict.fromkeys([mounted_base, *declared, *roots])
                                     if root and root != source_root]
        if query.get('game_entity'):
            from hio4_game_library import installed_root
            if installed_root(base, source_root) != source_root:
                raise ValueError('内置模型必须来自项目的游戏目录或已安装 DLC')
            query['dependency_roots'] = [] if source_root == base else [str(base)]
        catalog = catalog_source(query, index_path=source_index_path())
        catalog['dependency_issues'] = dependency_issues
        state = draft['state']
        source_uid = new_uid()
        state['sources'].append(dict(source_uid=source_uid,name=Path(query['source_path']).name,root_path=str(Path(query['source_path']).resolve())))
        known_tags = {c['source_tag'] for c in state['countries']}
        by_key, discovered = preparation_routes(effective_routes(state),state['project'])
        for item in catalog['rows']:
            tags = list(dict.fromkeys(m['country'] for m in item['memberships']
                                      if m.get('country') in known_tags))
            origin = next((c for c in state['countries'] if c['source_tag'] == (tags[0] if tags else 'GEN')), {})
            family_uid, model_uid, appearance_uid = new_uid(), new_uid(), new_uid()
            matches = routes_from_evidence(item['memberships'], by_key, discovered)
            route = matches[0] if matches else {}
            pending_family=dict(family_uid=family_uid,country_uid=origin.get('country_uid',''),major_class=route.get('major_class',''),subrange=route.get('subrange',''),name_en=item['entity'],name_zh='',numbering_member=False,sort_mode='auto')
            state['appearances'].append(dict(appearance_uid=appearance_uid,source_uid=source_uid,source_entity=item['entity'],name=item['entity']))
            state['models'].append(dict(model_uid=model_uid,family_uid="",pending_family=pending_family,appearance_uid=appearance_uid,
                source_uid=source_uid,source_entity=item['entity'],name_en=item['entity'],name_zh='',author='',
                is_base=True,numbering_member=False,enabled=False,recipient_tag=tags[0] if tags else 'GEN',route_uid=route.get('route_uid',''),
                route_uids=[r['route_uid'] for r in matches],
                import_selected=item['default_selected'],
                attach_import_mode='pending' if item['requires_attach_choice'] else 'independent',
                source_recipe=dict(source_path=str(Path(query['source_path']).resolve()),dependency_roots=query.get('dependency_roots',[]),entity=item['entity']),
                source_inventory=compact_inventory(item)))
        infer_preparation_defaults(state)
        sync_bindings(state)
        catalog['named_position_candidates'] = scan_new_positions(catalog, query, main['project'])
        draft['catalog'] = catalog_summary(catalog)
        return write(db,draft,q['preparation_revision'])
    if action == 'preparation_clear':
        removed=clear_owned_files(db,draft,main)
        for key in ('models','families','appearances','resources','attachments','icons','sources','deployments'):
            draft['state'][key] = []
        draft['catalog'] = None
        draft['removed_staging']=removed
        return write(db,draft,q['preparation_revision'])
    if action == 'preparation_save':
        edited = q['state']
        if edited['project']['project_uid'] != main['project']['project_uid']:
            raise ValueError('项目身份不匹配')
        old = {m['model_uid']:m for m in draft['state']['models']}
        for model in edited['models']:
            if model['model_uid'] not in old:
                raise ValueError('预备型号须来自扫描结果')
            for field in ('source_recipe','source_inventory','source_uid','source_entity','appearance_uid'):
                model[field] = old[model['model_uid']][field]
            model['enabled'] = False
            model['numbering_member'] = False
        edited['routes']=copy.deepcopy(main['routes'])
        refresh_profile(edited['project'],main)
        infer_preparation_defaults(edited)
        sync_bindings(edited)
        edited['families']=[]
        view=pending_view(edited,main)
        # Unmatched entries remain editable drafts without a formal family.
        incomplete={f['family_uid'] for f in view['families'] if not f.get('country_uid') or not f.get('major_class') or not f.get('subrange')}
        view['models']=[m for m in view['models'] if m['family_uid'] not in incomplete]
        view['families']=[f for f in view['families'] if f['family_uid'] not in incomplete]
        issues = validate(view)
        if issues:
            raise ValueError('\n'.join(issues))
        draft['state'] = edited
        return write(db,draft,q['preparation_revision'])
    if action != 'preparation_merge':
        raise ValueError('未知预备区操作')
    if q['revision'] != main['project']['revision']:
        raise ValueError('主项目修订已变化，请刷新')
    prepared=pending_view(draft['state'],main)
    chosen = [m for m in prepared['models'] if m.get('import_selected') and not m.get('deleted')]
    chosen.sort(key=lambda m:not m.get('is_base'))
    chosen_ids={m['model_uid'] for m in chosen}
    for m in chosen:
        if not m.get('is_base') and not m.get('variant_suffix','').strip():raise ValueError(m['name_en']+': 请填写改型后缀')
        if m.get('family_mode')=='existing' and not m.get('target_family_uid'):raise ValueError(m['name_en']+': 请选择已有家族')
        if m.get('target_family_uid') and not any(f['family_uid']==m['target_family_uid'] and not f.get('deleted') for f in main['families']):
            base=next((b for b in prepared['models'] if b.get('is_base') and b['family_uid']==m['family_uid'] and not b.get('deleted')),None)
            if not base or base['model_uid'] not in chosen_ids:raise ValueError(m['name_en']+': 请同时选择本批家族的基础型号合并')
        f=next(f for f in prepared['families'] if f['family_uid']==m['family_uid'])
        if m.get('reality_candidates') and not m.get('reality_role') and not m.get('routes_unlocked'):
            raise ValueError(m['name_en']+': 请确认现实定位或手动指定游戏定位')
        if not f.get('country_uid') or not m.get('route_uid'):
            raise ValueError(m['name_en']+': 请先确认国家与游戏定位')
    if not chosen:
        raise ValueError('请选择至少一个完整型号')
    next_state = copy.deepcopy(main)
    graphs = {}
    icon_registrar = DesignerIconRegistrar(next_state, new_uid)
    icons_bound = 0
    for original in chosen:
        m = copy.deepcopy(original)
        if not m.get('name_en','').strip() or not m.get('author','').strip():
            raise ValueError(m['source_entity']+': 请填写英文名称与作者')
        bindings = model_bindings(m)
        recipe = m['source_recipe']
        key = json.dumps([recipe['source_path'],recipe['dependency_roots']])
        graph = graphs.setdefault(key, None)
        if graph is None:
            graph = graphs[key] = SourceGraph(recipe['source_path'], recipe['dependency_roots'], index_path=source_index_path())
        check = graph.resolve({'entity':recipe['entity'],**({'mesh':m['source_mesh_override']} if m.get('source_mesh_override') else {})})
        if check['status']!='resolved':
            raise ValueError(m['source_entity']+': '+'; '.join(check['unresolved']))
        route = next((r for r in next_state['routes'] if r['route_uid']==bindings[0].get('route_uid')), None)
        if not route:
            raise ValueError('主项目缺少目标装备定位：'+bindings[0]['route'])
        family = copy.deepcopy(next(f for f in prepared['families'] if f['family_uid']==m['family_uid']))
        family['numbering_member'] = True
        family['major_class'] = (m.get('major_class') or family['major_class']) if not m.get('target_family_uid') else family['major_class']
        family['subrange'] = (m.get('subrange') or family['subrange']) if not m.get('target_family_uid') else family['subrange']
        m.update(enabled=True,numbering_member=True,route_uid=route['route_uid'],source_route_role=binding_spec(bindings[0])[3])
        m['symbol_slug'] = __import__('re').sub(r'[^A-Za-z0-9_]+','_',m['name_en']).strip('_')
        if not m['symbol_slug']:
            raise ValueError('英文名称需要至少一个英文字母或数字')
        m.pop('import_selected',None)
        m.pop('pending_family',None)
        m.pop('target_family_uid',None)
        m.pop('family_mode',None)
        for collection, record in [('families',family),('sources',next(x for x in draft['state']['sources'] if x['source_uid']==m['source_uid'])),('appearances',next(x for x in draft['state']['appearances'] if x['appearance_uid']==m['appearance_uid']))]:
            if not any(x[IDS[collection]]==record[IDS[collection]] for x in next_state[collection]):
                next_state[collection].append(copy.deepcopy(record))
        next_state['models'].append(m)
        c = next(c for c in next_state['countries'] if c['country_uid'] == family['country_uid'])
        game_tag = m.get('recipient_tag') or c.get('game_tag') or c['source_tag']
        next_state['deployments'].append(dict(binding_uid=new_uid(), model_uid=m['model_uid'],
                                              game_tag=game_tag, enabled=True))
        if m.get('source_mesh_override'):
            continue
        for binding in bindings:
            candidate = select_designer_icon(graph, m['source_inventory']['memberships'], binding['route'], c['source_tag'], binding.get('template'))
            if icon_registrar.bind(m, family, game_tag, binding_spec(binding)[0], candidate):
                icons_bound += 1
    # Save is revision-checked and validates the complete combined project before mutation.
    saved=save(db,next_state,'合并预备导入',q['revision'])
    ids = {m['model_uid'] for m in chosen}
    draft['state']['models'] = [m for m in draft['state']['models'] if m['model_uid'] not in ids]
    remaining_families = {m['family_uid'] for m in draft['state']['models']}
    draft['state']['families'] = [f for f in draft['state']['families'] if f['family_uid'] in remaining_families]
    added=len(saved['models'])-len(main['models'])
    return dict(merged=added,duplicates=len(chosen)-added, icons_bound=icons_bound, preparation=write(db,draft,q['preparation_revision']))
