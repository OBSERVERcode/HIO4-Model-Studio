"""Resolve new positioning against verified strategies; no guessed templates."""
def resolve_route(route):
    draft=dict(route)
    validate_template_fields(draft)
    if draft.get('kind')=='direct_pool':
        draft['adapter']='v23_naval_direct' if (draft.get('major_class')=='S' or draft.get('branch')=='sea') else 'source_direct_pool'
        draft.setdefault('weight',1234)
        draft['configuration_status']='ready' if draft.get('archetype') and draft.get('icon_gfx') else 'missing_fields'
        draft['configuration_note']='需有效游戏装备键、原 Entity、图标 GFX 和接收国；海军当前使用 V23 来源。'
        return draft
    if (draft.get('major_class')=='S' or draft.get('branch')=='sea'):
        raise ValueError('海军辅助装备路线尚未验证')
    if report := draft.get('named_discovery'):
        draft.update(adapter='source_named' if draft.get('named_template') else 'pending_auxiliary',
                     configuration_status='template_matched' if draft.get('named_template') else 'needs_adapter',
                     configuration_note=report.get('issue') or '已从装备定义生成具名模板，等待游戏内验证。')
        return draft
    from hio4_builder import _land_air_72_rows
    templates=_land_air_72_rows()
    candidate=templates.get(draft.get('probe_role')) or templates.get(draft.get('archetype'))
    if not candidate:
        candidate=next((r for r in templates.values() if r.get('archetype')==draft.get('archetype')),None)
    if candidate:
        draft.update(parent=inspect_route(draft).get('parent',''),adapter='land_air_72',probe_role=candidate['role'],archetype=candidate['archetype'],sprite=candidate['sprite'],configuration_status='template_matched',configuration_note='已匹配现有辅助链模板；资源源键与接收国仍需完整。')
    else:
        draft.update(adapter='pending_auxiliary',configuration_status='needs_adapter',configuration_note='无匹配模板；单个定位代码不足以推断模块和事件参数，需新增适配模板。')
    return draft


def export_routes(state):
    """Apply export mode to a copy, preserving stored positioning and identities."""
    import copy
    draft=copy.deepcopy(state)
    if draft['project'].get('model_import') is not None:
        return draft
    mode=draft['project'].get('export_import_mode','verified')
    if mode not in ('verified','auxiliary','direct_pool'):
        raise ValueError('未知导入方式')
    if mode=='verified':return draft
    active={m.get('route_uid') for m in draft['models'] if m.get('enabled') and not m.get('deleted')}
    for i,route in enumerate(draft['routes']):
        if route['route_uid'] not in active:continue
        kind='direct_pool' if mode=='direct_pool' or route.get('branch')=='sea' or route.get('major_class')=='S' else 'auxiliary'
        if route.get('kind')==kind:continue
        resolved=resolve_route({**route,'kind':kind})
        if resolved.get('configuration_status') in ('needs_adapter','missing_fields'):
            raise ValueError(f"{route.get('name',route['route_uid'])}: 所选导入方式缺少已验证模板或必要配置")
        draft['routes'][i]=resolved
    return draft


def verify_position(route, state, extra_roots=()):
    import json
    from pathlib import Path
    registry=json.loads((Path(__file__).resolve().parents[1]/'shared/official_registry.json').read_text('utf-8'))
    key=route.get('archetype')
    found=next((r for r in registry if r['name']==key),None)
    if found is None and route.get('branch') in ('land', 'air') and key:
        from hio4_named_routes import NamedRouteDiscovery, source_roots, KEY
        if not KEY.fullmatch(key):
            raise ValueError('装备族键包含无效字符')
        definition_root = route.get('definition_root')
        if definition_root and not (Path(definition_root) / 'common/units').is_dir():
            raise ValueError('所选来源目录缺少 common/units')
        if (settings := state['project'].get('model_import')) is not None and state['project'].get('game_root'):
            from hio4_model_import import EquipmentHost, import_settings
            host = EquipmentHost(state['project']['game_root'], import_settings(settings))
            report = host.model_binding(key, route.get('parent'), route.get('sprite'))
            if report is not None:
                duplicate = any(r['route_uid'] != route.get('route_uid') and r.get('archetype') == key and
                                r.get('named_template') for r in state['routes'])
                if duplicate:
                    raise ValueError('此装备族已有具名模板，请编辑已有定位')
                result = {**route, 'kind': 'auxiliary', 'named_discovery': report,
                          'definition_verified': True, 'definition_kind': 'archetype',
                          'definition_source': report['definition_source'],
                          'named_template': None if report.get('issue') else report}
                if not report.get('issue'):
                    result.update(parent=report['parent'], sprite=report['sprite'])
                return result
        discovery = NamedRouteDiscovery(source_roots(state, [*extra_roots, definition_root]))
        if discovery.family_for(key) not in (None, key):
            raise ValueError('请选择装备族作为定位，在父型号中填写具体底盘')
        if discovery.family_for(key) == key:
            if any(r['route_uid'] != route.get('route_uid') and r.get('archetype') == key and r.get('named_template')
                   for r in state['routes']):
                raise ValueError('此装备族已有具名模板，请编辑已有定位')
            overrides = {}
            for line in (route.get('module_overrides') or '').splitlines():
                if not line.strip():
                    continue
                slot, _, module = (item.strip() for item in line.partition('='))
                if not KEY.fullmatch(slot) or not KEY.fullmatch(module) or slot in overrides:
                    raise ValueError('每行填写一个唯一的 模块槽位 = 模块代码')
                overrides[slot] = module
            report = discovery.discover(key, route.get('parent'), route.get('sprite'), overrides)
            result = {**route, 'kind':'auxiliary', 'named_discovery':report, 'named_template':None,
                      'definition_verified':True, 'definition_kind':'archetype',
                      'definition_source':str(discovery.equipment[key][0][2])}
            if report.get('parent'):
                result['parent'] = report['parent']
            if report.get('sprite'):
                result['sprite'] = report['sprite']
            if not report.get('issue'):
                result['named_template'] = report
            return result
    if found is None:
        from hio4_game import scan_equipment
        roots=[Path(state['project'].get('game_root') or '')]+[Path(s['root_path']) for s in state['sources'] if s.get('root_path') and s.get('kind') in ('mod','workshop')]
        found=next((r for r in scan_equipment([p for p in roots if (p/'common/units/equipment').is_dir()]) if r['name']==key),None)
    if found is None:raise ValueError('装备键未在游戏或已登记 Mod 代码中找到，不能登记链路')
    if found.get('definition_kind')=='equipment' or (found.get('wrapper')!='duplicate_archetypes' and found.get('fields',{}).get('archetype') and found.get('fields',{}).get('is_archetype')!='yes'):
        raise ValueError('请选择装备族或角色入口，不使用单项科技型号')
    return {**route,'definition_verified':True,'definition_source':found['source']}


def inspect_route(route):
    """Read actual compiled template values without changing the route."""
    import re
    from hio4_builder import _land_air_72_rows, _legacy_compiler, LAND_AIR_PROBE, _extract_block
    if route.get('kind') == 'direct_pool':
        return {'kind':'direct_pool','evidence':'国家池没有 parent、visual_level 或变体模块要求'}
    if route.get('named_template'):
        from hio4_source_build import compile_named_binding, project_binding
        template = compile_named_binding(project_binding(route))
        return {**route['named_template'], 'adapter':'source_named',
                'equipment_template':template['equipment'], 'event_template':template['effect'],
                'evidence':'字段已从来源装备、单位和模块定义核对，游戏内效果待验证。'}
    if report := route.get('named_discovery'):
        return {**report, 'evidence':report.get('issue')}
    rows = _land_air_72_rows()
    template = rows.get(route.get('probe_role')) or rows.get(route.get('archetype'))
    if template is None:
        template = next((r for r in rows.values() if r['archetype']==route.get('archetype')),None)
    if template is None or template['archetype'] != route.get('archetype'):
        return {'evidence':'没有匹配的已验证模板；字段登记不代表能够生成'}
    g = _legacy_compiler()
    equipment = _extract_block(g,g.read_texts(sorted((LAND_AIR_PROBE/'common/units/equipment').glob('*.txt'))),template['equipment'])
    events = g.variant_blocks(g.read_texts(sorted((LAND_AIR_PROBE/'events').glob('*.txt'))))
    effect = events.get(template['equipment'],'')
    values = {k:v.strip('"') for k,v in re.findall(r'\b(\w+)\s*=\s*([^\s{}]+)',equipment)}
    values.update(sprite=template['sprite'],probe_role=template['role'],adapter='land_air_72')
    values['equipment_template']=equipment
    values['event_template']=effect
    values['evidence']='已读取成功模板原文；历史整包反馈，非本次逐字段局内验证'
    return values

def validate_template_fields(route):
    if route.get('kind') != 'auxiliary': return
    effective = inspect_route(route)
    if not effective.get('parent'): return
    for key in ('parent','sprite'):
        if route.get(key) and route[key] != effective.get(key):
            raise ValueError(f'{key} 与生成模板不一致：模板为 {effective.get(key)}，请新增适配器后使用不同参数')
