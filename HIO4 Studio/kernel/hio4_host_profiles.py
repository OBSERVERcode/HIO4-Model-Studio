"""Project role identities and host-specific mapping overlays."""
import copy,json
from pathlib import Path

SHARED=Path(__file__).resolve().parents[1]/'shared'
PROFILES=json.loads((SHARED/'host_profiles.json').read_text('utf8'))
ROLES={r['id']:r for r in json.loads((SHARED/'reality_catalog.json').read_text('utf8'))}
HOST_FAMILIES={key:{r['archetype'] for r in profile['routes']} for key,profile in PROFILES.items()}
EXCLUSIVE=set().union(*HOST_FAMILIES.values())
TIER_ALIASES={key for profile in PROFILES.values() for key in profile.get('tier_aliases',{})}


def host(project):
    return (project.get('model_import') or {}).get('host_kind','vanilla')


def ensure_profile(state):
    p=state['project']
    profile=PROFILES.get(host(p),{})
    if profile.get('roles'):
        keys={r.get('archetype') for r in state['routes']}
        ids={r['id'] for r in p.get('reality_catalog',[])}
        for route in profile['routes']:
            if route['archetype'] not in keys and route['route_uid'] not in p.get('deleted_route_ids',[]):
                state['routes'].append(copy.deepcopy(route))
        for role in profile['roles']:
            if role['id'] not in ids and role['id'] not in p.get('deleted_reality_ids',[]):
                p.setdefault('reality_catalog',[]).append(copy.deepcopy(role))
    # Migrate only the imported aliases, never an edited role or a source record.
    if p.get('utt_assignment_version')!=2 or p.get('standard_role_version')==1:
        return
    aliases=PROFILES['utt']['aliases']
    old={x['id']:aliases[x['id']] for x in p.get('reality_catalog',[])
         if x['id'] in aliases and x['name']==ROLES[aliases[x['id']]]['name']
         and x['id'] not in p.get('reality_position_overrides',{})}
    for item in state.get('families',[])+state.get('models',[]):
        target=old.get(item.get('reality_role'))
        if not target:continue
        row=ROLES[target]
        item.update(reality_role=target,reality_major=row['major'],reality_group=row['group'])
    for route in state['routes']:
        if route.get('reality_roles'):
            route['reality_roles']=[r for r in route['reality_roles'] if r not in old]
    p['reality_catalog']=[x for x in p.get('reality_catalog',[]) if x['id'] not in old]
    p['standard_role_version']=1


def effective_routes(state):
    p=state['project']
    key=host(p)
    defaults=PROFILES.get(key,{}).get('links',{})
    links=p.get('role_links',{}).get(key,{})
    result=[]
    claimed=set()
    for route in state['routes']:
        family=route.get('archetype')
        if family in EXCLUSIVE and family not in HOST_FAMILIES.get(key,()) and not route.get('definition_verified'):continue
        if family in TIER_ALIASES and not route.get('definition_verified'):continue
        roles=[r for r in route.get('reality_roles') or [route.get('reality_role')] if r and r not in defaults and r not in links]
        if family not in claimed and (route.get('official_catalog_key') or family in EXCLUSIVE or route.get('definition_verified')):
            roles.extend(r for r,targets in defaults.items() if r not in links and family in targets)
            claimed.add(family)
        roles.extend(r for r,targets in links.items() if route['route_uid'] in targets)
        result.append(dict(route,reality_roles=list(dict.fromkeys(roles))))
    return result


def roles_by_id(project):
    labels=PROFILES.get(host(project),{}).get('role_labels',{})
    overrides=project.get('reality_position_overrides',{})
    return {r['id']:{**r,**labels.get(r['id'],{}),**overrides.get(r['id'],{})}
            for r in [*ROLES.values(),*project.get('reality_catalog',[])]
            if r['id'] not in project.get('deleted_reality_ids',[])}
