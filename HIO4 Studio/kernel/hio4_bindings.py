"""Equipment bindings are derived data, owned by the position mapping."""
def sync_bindings(state):
    from hio4_source_build import binding_spec, project_binding
    families={f['family_uid']:f for f in state['families']}
    from hio4_host_profiles import ensure_profile,effective_routes,roles_by_id
    ensure_profile(state)
    routes=effective_routes(state)
    roles=roles_by_id(state['project'])
    by_id={r['route_uid']:r for r in routes}
    by_role={}
    for route in routes:
        for role in route['reality_roles']:
            by_role.setdefault(role,[]).append(route)
    for model in state['models']:
        if model.get('deleted'):
            continue
        family=families.get(model.get('family_uid'),{})
        role=model.get('reality_role') or family.get('reality_role')
        if role:
            # A single appearance may have several confirmed catalog roles.
            # Coalescing by route keeps vanilla's shared target unique.
            roles_for_model=[role,*model.get('additional_roles',[])]
            selected=list({r['route_uid']:r for item in roles_for_model for r in by_role.get(item,[])}.values())
            if role in roles:
                model.update(reality_major=roles[role]['major'],reality_group=roles[role].get('group',''))
        elif not model.get('source_recipe'):
            continue
        else:
            ids=model.get('route_uids') or ([model['route_uid']] if model.get('route_uid') else []) or family.get('route_uids') or ([family['route_uid']] if family.get('route_uid') else [])
            selected=[by_id[uid] for uid in dict.fromkeys(ids) if uid in by_id]
        primary=model.get('route_uid')
        if role and selected:
            host_key=(state['project'].get('model_import') or {}).get('host_kind','vanilla')
            manual=state['project'].get('role_links',{}).get(host_key,{}).get(role,[])
            if manual:
                primary=manual[0]
        selected.sort(key=lambda r:r['route_uid']!=primary)
        if role and not selected:
            model['host_unmapped']=True
        else:model.pop('host_unmapped',None)
        model['route_uids']=[r['route_uid'] for r in selected]
        model['route_uid']=selected[0]['route_uid'] if selected else ''
        if model.get('is_base') and role:
            family.update(route_uids=list(model['route_uids']),route_uid=model['route_uid'],reality_role=role)
        if not model.get('source_recipe'):continue
        bindings=[]
        for route in selected:
            binding=project_binding(route)
            if not any(b['route']==binding['route'] for b in bindings):
                bindings.append(binding)
        model['equipment_bindings']=bindings
        if bindings and not bindings[0]['route'].startswith('unsupported:'):
            model['source_route_role']=binding_spec(bindings[0])[3]
        else:model.pop('source_route_role',None)
    return state
