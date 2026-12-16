"""Adapt project models to the source generator without multiplying model identities."""
import hashlib
import json
import re
import tempfile
from pathlib import Path
from hio4_source_build import binding_spec, build_sources, model_bindings
from hio4_symbols import semantic_stem, author_namespace
from hio4_source_icons import designer_icon_name
from hio4_source_cutoff import write_source_cutoffs
from hio4_model_import import ImportPlan, import_settings


def export_catalog(state, selected, numbers, stage, ownership, model_stage, model_ownership, copy_tree):
    if not selected and not import_settings(state['project'].get('model_import'))['joint_medium_mask']:
        return [], []
    project_key = hashlib.blake2s(state['project']['project_uid'].encode(), digest_size=6).hexdigest()
    import_config = state['project'].get('model_import')
    if import_config is not None:
        settings = import_settings(import_config)
        if not any(settings[key] for key in ('add_models', 'shield_host', 'shield_game_models', 'shield_icons', 'shield_game_icons', 'debug_names')):
            return [], []
        return export_model_import(state, selected, numbers, stage, ownership, model_stage,
                                   model_ownership, copy_tree, project_key, settings)
    families={f['family_uid']:f for f in state['families']}
    countries={c['country_uid']:c for c in state['countries']}
    model_icons = {}
    for icon in state['icons']:
        if not icon.get('auto_binding') or not icon.get('enabled', True):
            continue
        key = (icon['model_uid'], icon['archetype'])
        model_icons.setdefault(key, []).append(designer_icon_name(state['project']['file_prefix'], icon))
    groups={}
    cutoffs, graphs, visual_alias_owners = {}, {}, {}
    from hio4_preparation import source_index_path
    index_path = source_index_path()
    for model,route,deployment in selected:
        key=deployment['game_tag']
        groups.setdefault(key,[]).append(model)
    for index,(tag,models) in enumerate(groups.items()):
        namespace = f'hio4cat{project_key}{index}'
        source=models[0]['source_recipe']['source_path'];deps=models[0]['source_recipe']['dependency_roots']
        ordered=[];pending=list(models)
        while pending:
            ready=[m for m in pending if not m.get('reuse_model_uid') or m['reuse_model_uid'] in {x['model_uid'] for x in ordered}]
            if not ready:raise ValueError('完整复用目标未导出到同一国家或存在循环')
            ordered.extend(ready);pending=[m for m in pending if m not in ready]
        models=ordered
        specs=[]
        model_stems={}
        for model in models:
            family=families[model['family_uid']];country=countries[family['country_uid']]['source_tag']
            bindings=model_bindings(model)
            role=binding_spec(bindings[0])[3]
            ident=numbers[model['model_uid']]
            stem=semantic_stem(model,ident,country,role);model_stems[model['model_uid']]=stem
            recipe = model['source_recipe']
            source_key = recipe['source_path'], tuple(recipe['dependency_roots'])
            positions = {(archetype, sprite) for archetype, _, sprite, _ in map(binding_spec, bindings)}
            cutoffs.setdefault(source_key, []).append((recipe['entity'], tag, positions, model.get('source_inventory', {})))
            spec=dict(stem=stem,entity=model['source_recipe']['entity'],
                source_path=model['source_recipe']['source_path'],dependency_roots=model['source_recipe']['dependency_roots'],
                equipment_bindings=bindings,visual_level=int(re.sub(r'^[A-Z]+','',str(ident))),
                first_service_year=family.get('first_service_year'),
                author=author_namespace(model.get('author')),country=country,position=role,
                family=re.sub(r'[^A-Za-z0-9_]+','_',family.get('name_en') or model['name_en']),
                name_en=model['name_en'],name_zh=model.get('name_zh') or model['name_en'])
            variant_icons = {}
            for binding in bindings:
                route_key = binding['route']
                icons = model_icons.get((model['model_uid'], binding_spec(binding)[0]), [])
                if len(icons) == 1:
                    variant_icons[route_key] = icons[0]
            if variant_icons:
                spec['variant_icons'] = variant_icons
            if model.get('source_mesh_override'):spec['mesh']=model['source_mesh_override']
            if model.get('reuse_model_uid'):spec['reuse']=model_stems[model['reuse_model_uid']]
            specs.append(spec)
        with tempfile.TemporaryDirectory(prefix='hio4_catalog_') as temp:
            package=Path(temp)/'generated'
            result=build_sources(dict(source_path=source,dependency_roots=list(deps),models=specs,
                output_dir=str(package),name='HIO4 catalog export',recipient=tag,split_models=True,
                namespace_prefix=namespace), graphs=graphs, index_path=index_path)
            if result['status']=='blocked':
                raise ValueError(str(result['blocked']))
            for item in result['models']:
                for alias in item['visual_aliases']:
                    if visual_alias_owners.setdefault(alias, item['stem']) != item['stem']:
                        raise ValueError('不同型号生成了同一个编号 Entity：' + alias)
            # Project builder owns package identity and installers; generated game files remain unchanged.
            for filename in ('descriptor.mod','install.cmd','uninstall.cmd'):
                (package/filename).unlink()
            for filename in (f'common/units/equipment/zz_{tag}_equipment.txt',
                             f'common/on_actions/{tag}_on_actions.txt', f'events/{tag}_events.txt'):
                path = package / filename
                if path.is_file():
                    path.rename(path.with_name(f'{namespace}_{path.name}'))
            (package/'build_manifest.json').rename(package/('catalog_'+tag+'_manifest.json'))
            audit = 'catalog_'+tag+'_manifest.json'
            copy_tree(package, model_stage, model_ownership, include=lambda relative: relative != audit)
            copy_tree(package, stage, ownership, include=lambda relative: relative == audit)
    return write_source_cutoffs(stage, ownership, ((graphs[key], models) for key, models in cutoffs.items()))


def export_model_import(state, selected, numbers, stage, ownership, model_stage, model_ownership, copy_tree, project_key, settings):
    from hio4_preparation import source_index_path
    from hio4_source_scan import parse

    plan, specs = registration_plan(state, selected, numbers, project_key, settings)

    def checked_write(base, owned, relative, data):
        path = base / relative
        digest = hashlib.sha256(data).hexdigest()
        if path.exists() and owned.get(relative) != digest:
            raise ValueError('模型导入的输出路径冲突：' + relative)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        owned[relative] = digest

    def write(relative, script, bom=False):
        if relative.endswith(('.txt', '.asset', '.gfx')):
            parse(script)
        checked_write(model_stage, model_ownership, relative, script.encode('utf-8-sig' if bom else 'utf-8'))

    plan.emit(write, lambda relative, data: checked_write(stage, ownership, relative, data))
    audit = dict(mode=settings, host=str(plan.host.root), native_aliases=plan.aliases,
                 shielded=plan.shielded, shield_targets=plan.shield_targets, registrations=[
                     {field: row.get(field) for field in ('model_uid','tier_mode','stem', 'service_year', 'year', 'tech', 'equipment', 'canonical_archetype', 'archetype',
                                                         'parent', 'sprite', 'level', 'pool_weight', 'tag', 'registration', 'primary', 'derived_variant_name')}
                     for row in plan.rows], runtime_status='not_tested_in_this_build')
    if settings['add_models']:
        graphs = {}
        index_path = source_index_path()
        for tag, group in specs.items():
            referenced, extracted = [], []
            for spec in group:
                # A host-owned entity already exists at runtime. Keep the patch independent of meshes and textures.
                from hio4_game_library import installed_root
                source = Path(spec['source_path']).resolve()
                native = installed_root(plan.host.game, source) == source
                if native and spec.get('mesh'):
                    raise ValueError('本机游戏实体仅支持原引用，请使用独立的自有资源进行网格替换')
                if (native or source == plan.host.root) and not spec.get('mesh') and not spec.get('reuse'):
                    referenced.append(spec)
                else:
                    extracted.append(spec)
            for spec in referenced:
                target = plan.masked_references.get(spec['entity'], spec['entity'])
                stem = spec['stem']
                if re.fullmatch(r'[A-Za-z0-9_]+', target) is None:
                    raise ValueError('宿主实体名称无效：' + target)
                write(f'gfx/entities/{stem}.asset', f'entity = {{ name = "{stem}_entity" clone = "{target}" }}\n')
                if spec['import_aliases']:
                    write(f'gfx/entities/zz_hio4_visual_{stem}_{tag}.asset', ''.join(
                        f'entity = {{ name = "{alias}" clone = "{stem}_entity" }}\n' for alias in spec['import_aliases']))
            referenced_stems = {spec['stem'] for spec in referenced}
            for spec in extracted:
                if spec.get('reuse') in referenced_stems:
                    stem, target = spec['stem'], spec['reuse']
                    write(f'gfx/entities/{stem}.asset',
                          f'entity = {{ name = "{stem}_entity" clone = "{target}_entity" }}\n')
                    if spec['import_aliases']:
                        write(f'gfx/entities/zz_hio4_visual_{stem}_{tag}.asset', ''.join(
                            f'entity = {{ name = "{alias}" clone = "{stem}_entity" }}\n' for alias in spec['import_aliases']))
                    referenced_stems.add(stem)
            extracted = [spec for spec in extracted if spec['stem'] not in referenced_stems]
            if extracted:
                with tempfile.TemporaryDirectory(prefix='hio4_catalog_') as temp:
                    package = Path(temp) / 'generated'
                    first = extracted[0]
                    result = build_sources(dict(source_path=first['source_path'], dependency_roots=first['dependency_roots'],
                        models=extracted, output_dir=str(package), name='HIO4 model assets', recipient=tag, split_models=True),
                        graphs=graphs, index_path=index_path)
                    if result['status'] == 'blocked':
                        raise ValueError(str(result['blocked']))
                    copy_tree(package, model_stage, model_ownership, include=lambda relative: relative.startswith('gfx/'))
            audit.setdefault('referenced_models', []).extend(sorted(referenced_stems))
    checked_write(stage, ownership, 'mapping/model_import.json',
                  json.dumps(audit, ensure_ascii=False, indent=2).encode('utf-8'))
    return ([plan.host.name] if plan.host.name else []), []


def registration_plan(state, selected, numbers, project_key, settings):
    plan = ImportPlan(state['project'].get('game_root'), settings, f'hio4cat{project_key}')
    families = {row['family_uid']: row for row in state['families']}
    countries = {row['country_uid']: row['source_tag'] for row in state['countries']}
    grouped = {}
    for model, _, deployment in selected:
        grouped.setdefault(deployment['game_tag'], []).append(model)
    plan.prepare_tiers(grouped,families)
    specs = {}
    for tag, models in grouped.items():
        pending, known = list(models), {}
        while pending:
            ready = [model for model in pending if not model.get('reuse_model_uid') or model['reuse_model_uid'] in known]
            if not ready:
                raise ValueError('完整复用目标未导出到同一国家或存在循环')
            for model in ready:
                family = families[model['family_uid']]
                country = countries[family['country_uid']]
                bindings = model_bindings(model)
                positions = list(map(binding_spec, bindings))
                ident = numbers[model['model_uid']]
                level = int(re.sub(r'^[A-Z]+', '', str(ident)))
                stem = semantic_stem(model, ident, country, positions[0][3])
                known[model['model_uid']] = stem
                recipe = model['source_recipe']
                aliases = plan.register(stem, model, family, country, tag, positions, level)
                spec = dict(stem=stem, entity=recipe['entity'], country=country, position=positions[0][3],
                            equipment_bindings=bindings, visual_level=level, appearance_only=True, import_aliases=aliases,
                            source_path=recipe['source_path'], dependency_roots=recipe['dependency_roots'],
                            first_service_year=model.get('first_service_year') or family['first_service_year'], name_en=model['name_en'],
                            author=author_namespace(model.get('author')),
                            family=re.sub(r'[^A-Za-z0-9_]+', '_', family.get('name_en') or model['name_en']))
                if model.get('source_mesh_override'):
                    spec['mesh'] = model['source_mesh_override']
                if model.get('reuse_model_uid'):
                    spec['reuse'] = known[model['reuse_model_uid']]
                specs.setdefault(tag, []).append(spec)
            pending = [model for model in pending if model not in ready]

    return plan, specs


def visual_preview(state,defaults=None):
    # Imported registrations are a historical baseline, independent of the export planner.
    if (state['project'].get('registration_review') == 'UTT 1.1' and
            (state['project'].get('model_import') or {}).get('host_kind') == 'utt'):
        from hio4_tier_plan import project_plan
        schedule=project_plan(state)
        levels={(r['uid'],r['tag'],h):v['level'] for h,v in (defaults or {}).items() for r in v['targets']}
        result = {}
        targets = {r['route_uid']:r.get('archetype') for r in state['routes']}
        for model in state['models']:
            row = model.get('registration_record')
            if not row or row.get('类别') == '未分类' or model.get('deleted'):
                continue
            if row.get('类别')=='海军通用池':
                target=schedule.get((model['model_uid'],'GEN',row['船体族']),{}).get('equipment') or row['船体族']
                result[model['model_uid']] = [f"default · {target} · weight {row['weight']}"]
                continue
            actual = [targets[r] for r in model.get('route_uids',[]) if targets.get(r)]
            year=model.get('first_service_year')
            picks=[schedule.get((model['model_uid'],model.get('recipient_tag'),name),{}) for name in actual]
            if len(picks)==1 and (level:=levels.get((model['model_uid'],model.get('recipient_tag'),picks[0].get('equipment')))):
                result[model['model_uid']]=[f"E · {model['recipient_tag']} · {picks[0]['year']} · 高段默认 · VL {level}"]
                continue
            if (model.get('prior_registration') and not model.get('preferred_default')
                    and len(picks)==1 and picks[0].get('equipment')==row.get('具体装备')
                    and row.get('类别')=='低段附加' and actual[0]==row.get('定位')):
                result[model['model_uid']]=[f"E · {model['recipient_tag']} · {picks[0]['year']} · 低段附加 · VL {row['视觉等级']}"]
                continue
            if actual and isinstance(year,int) and (any(p.get('mode') not in (None,'floor') for p in picks) or bool(model.get('preferred_default'))!=(row.get('类别')=='高段默认') or len(actual)>1 or actual[0]!=row.get('定位') or str(year)!=str(row.get('科技年'))):
                choices=[]
                for name,pick in zip(actual,picks):
                    chosen=pick.get('year')
                    label=str(chosen) if chosen is not None else '待核对'
                    choices.append(f'{name} · {year} → {label}')
                result[model['model_uid']]=choices
                continue
            priority = ('VL ' + row['视觉等级'] if row.get('视觉等级')
                        else 'weight ' + row['weight'] if row.get('weight') else '')
            result[model['model_uid']] = [' · '.join(filter(None, [
                'E' if state['project'].get('utt_assignment_version')==2 and row.get('视觉等级') else 'UTT', row.get('国家'), row.get('科技年'), row.get('类别'), priority]))]
        return result
    from hio4_builder import runtime_numbers
    from hio4_core import calculate_numbers
    from hio4_bindings import sync_bindings
    from hio4_numbering import freeze_symbols
    from copy import deepcopy
    project = state['project']
    if project.get('model_import') is None or not project.get('game_root'):
        return {}
    models = {m['model_uid']:m for m in state['models'] if m.get('source_recipe') and m.get('enabled') and not m.get('deleted')}
    if not models:
        return {}
    try:
        draft = freeze_symbols(sync_bindings(deepcopy(state)))
        numbers = runtime_numbers(draft, calculate_numbers(draft))
        settings = import_settings(project['model_import'])
        ready = {m['model_uid']:m for m in draft['models'] if m['model_uid'] in models}
        selected = [(ready[d['model_uid']], None, d) for d in draft['deployments']
                    if d.get('enabled',True) and d['model_uid'] in ready]
        plan, _ = registration_plan(draft, selected, numbers, 'preview', settings)
        plan.assign_priorities()
        result = {}
        for row in plan.rows:
            label = (f"weight {row['pool_weight']}" if 'pool_weight' in row
                     else f"VL {row['level']}" if 'level' in row else 'shield')
            result.setdefault(row['model']['model_uid'],[]).append(f"{row['tag']} · {row['year']} · {label}")
        return result
    except (ValueError, KeyError, TypeError, OSError, IndexError) as exc:
        return {'_error':[str(exc)]}
