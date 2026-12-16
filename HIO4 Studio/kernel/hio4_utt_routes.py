"""UTT 3.0 named catalog. Generate only host references, not physical assets."""
import json,re,hashlib
from collections import Counter,defaultdict
from pathlib import Path
from hio4_symbols import localized_name, label_language

def registration_targets(state,roles,native,assets,U,direct=None):
    """Expand distinct destinations, retaining default status on the primary only."""
    rows=[]
    models={m['model_uid']:m for m in state['models'] if m.get('enabled') and not m.get('deleted')}
    routes={r['route_uid']:r for r in state['routes']}
    icons=defaultdict(list)
    for icon in state['icons']:
        if icon.get('enabled',True) and icon.get('model_uid'):
            icons[icon['model_uid']].append(icon)
    from hio4_tier_plan import project_plan
    live=defaultdict(lambda:{'tiers':[]})
    for equipment,info in roles.items():
        live[info[1]]['tiers'].append(dict(year=info[3],technology=info[5],equipment=equipment))
    schedule=project_plan(state,live=live,strict=True)
    claimed=set()
    seen=set()
    for dep in state['deployments']:
        uid=dep['model_uid']
        t=dep['game_tag']
        if dep.get('deleted') or not dep.get('enabled',True) or uid not in models:
            continue
        model=models[uid]
        origin=model['registration_record']
        source_by_role={r['record']['定位']:r['record'] for r in reversed(model.get('original_registrations',[]))}
        if not re.fullmatch('[A-Z0-9]{3}',t) or t=='GEN':
            raise ValueError('无效国家 '+t)
        ent=model['source_entity']
        if ent not in assets or not re.fullmatch('[a-zA-Z0-9_.-]+',ent):
            raise ValueError('无法引用 UTT '+ent)
        primary=model.get('route_uid')
        if not primary:
            raise ValueError('当前宿主未映射 '+model['name_zh'])
        for rid in dict.fromkeys([primary,*model.get('route_uids',[])]):
            ro=routes[rid]['archetype']
            # Vanilla-only support role has no numbered UTT E route.
            if ro=='armored_support_vehicle' and not any(info[1]==ro for info in roles.values()):
                if direct is None:raise ValueError('缺少装甲支援车池输出')
                direct[t,'armored_support_vehicle_1'].add(ent)
                continue
            pick=schedule.get((uid,t,ro),{})
            if pick.get('mode')=='ambiguous':
                raise ValueError(f"同年有多个科技档位，请确认 {ro} · {pick['year']}")
            h=pick.get('equipment')
            if not h:
                raise ValueError(f"无对应的 UTT 科技 {model['name_zh']} · {ro} · {model.get('first_service_year')}")
            if (uid,t,h) in seen:
                continue
            seen.add((uid,t,h))
            k,ro,sp,y,tf,te,vl=roles[h]
            main=rid==primary and model['preferred_default'] and k not in native
            if main and (t,k,sp) in claimed:
                raise ValueError('同一位置重复默认 '+t+' '+h)
            if main:
                claimed.add((t,k,sp))
            links=[i for i in icons[uid] if i.get('archetype')==ro
                   or (not source_by_role and rid==primary and ro==origin.get('定位'))]
            icon=next((i['relative_path'] for i in reversed(links) if i.get('add_to_pool',True)),'')
            explicit={i['relative_path'] for i in links if i.get('default_for_chassis')}
            if len(explicit)>1:raise ValueError('同一底盘重复指定生产图标 '+t+' '+h)
            production=next(iter(explicit),icon if main else '')
            for texture in (icon,production):
                if texture and (not texture.lower().startswith('gfx/') or not texture.lower().endswith('.dds')
                        or '..' in Path(texture).parts or not (U/texture).is_file()
                        or re.search(r'[{}"#\r\n]',texture)):
                    raise ValueError('无效图标 '+texture)
            rows.append(dict(uid=uid,t=t,h=h,k=k,role=ro,sp=sp,y=y,tf=tf,te=te,vl=vl,m=ent,order_name=model.get('registration_sort_name') or model['name_en'],name=model['name_en'],zh=model.get('linked_names',{}).get(ro,model['name_zh']),main=main,icon=icon,production=production,explicit=bool(explicit),author=model.get('author','UTT')))
    return share_cas(rows,roles,native)


def share_cas(rows,roles,native):
    """Reuse the source appearance on the matching naval role of the same frame."""
    seen={(r['t'],r['h'],r['m']) for r in rows}
    defaults={(r['t'],r['k'],r['sp']) for r in rows if r['main']}
    assigned={(r['t'],r['h']) for r in rows if r['production']}
    for r in sorted(rows,key=lambda a:not a['main']):
        if r['role'] not in ('small_plane_cas_airframe','cv_small_plane_cas_airframe'):
            continue
        h=r['h'].replace('_cas_','_naval_bomber_',1)
        ident=(r['t'],h,r['m'])
        if h not in roles or ident in seen:continue
        k,role,sp,y,tf,te,vl=roles[h]
        if k!=r['k'] or te!=r['te']:continue
        slot=(r['t'],k,sp)
        main=r['main'] and k not in native and slot not in defaults
        if main:defaults.add(slot)
        prod=r['icon'] if main and (r['t'],h) not in assigned else ''
        rows.append(dict(r,h=h,role=role,sp=sp,main=main,explicit=False,production=prod,shared_from=r['h']))
        seen.add(ident)
    return rows


def render(state, *, catalog_only=False, evidence=None):
    pr=state['project']
    G=Path(pr['game_root'])
    U=Path(pr['model_import']['host_path'])
    from hio4_portable import valid_utt
    from hio4_game_install import valid_game_root
    if not valid_utt(U):raise ValueError('请选择 UTT 3.0 的 Steam 目录 3413890094')
    if not catalog_only and not valid_game_root(G):raise ValueError('请先指定 HOI4 游戏目录')
    DB=Path('gfx/interface/equipmentdesigner/graphic_db')
    majors='USA SOV GER ENG FRA ITA JAP CHI PRC'.split()
    def read(p):return p.read_bytes().decode('utf-8-sig',errors='replace')
    pat=re.compile(r'#[^\r\n]*|"(?:\\.|[^"\\])*"|([^\s{}="#<>!]+)\s*=\s*\{|[{}]')
    class Node:
     def __init__(self,k,m):self.k=k;self.a=m.start();self.i=m.end();self.cs=[]
     def sub(self,k):return next((x for x in self.cs if x.k==k),None)
     def body(self,s):return s[self.i:self.b-1]
     def src(self,s):return s[self.a:self.b]
     def text(self,s):
      i=self.i;parts=[]
      for x in self.cs:parts.append(s[i:x.a]);i=x.b
      return re.sub('#[^\n]*','', ''.join(parts)+s[i:self.b-1])
     def data(self,s):return dict(re.findall(r'([\w.-]+)\s*=\s*"?([^"\s{}#]+)',self.text(s)))
     def ls(self,s,k):
      x=self.sub(k)
      return re.findall(r'[^\s{}"]+',re.sub('#[^\n]*','',x.body(s))) if x else []
    def parse(s):
     top=[];st=[]
     for m in pat.finditer(s):
      if m[0][0] in '#"':continue
      if m[0]=='}':
       if not st:continue
       st.pop().b=m.end()
      else:
       x=Node(m[1] or '',m)
       (st[-1].cs if st else top).append(x);st.append(x)
     for x in st:x.b=len(s)
     return top
    def walk(xs):
     for x in xs:
      yield x
      yield from walk(x.cs)
    def files(folder,pat='*.txt'):return sorted((U/folder).glob(pat),key=lambda p:p.name.lower())
    eq={};tech=defaultdict(list);assets={};overrides=set();pools=[];langs={};sprites={}
    for f in files('common/units/equipment'):
     s=read(f)
     for t in parse(s):
      if t.k!='equipments':continue
      for x in t.cs:
       a=x.data(s);eq[x.k]=(f.name,a)
    special=set()
    for f in files('common/technologies'):
     s=read(f)
     for t in parse(s):
      if t.k!='technologies':continue
      for x in t.cs:
       if x.data(s).get('is_special_project_tech')=='yes':special.add((f.name,x.k))
       for k in x.ls(s,'enable_equipments'):tech[k].append((f.name,x.k,x.data(s).get('start_year','')))
    for f in files('common/units'):
     s=read(f)
     for t in parse(s):
      if t.k=='sub_units':
       for x in t.cs:
        if x.sub('need'):sprites[x.k]=(x.data(s).get('sprite',x.k),list(x.sub('need').data(s)))
    for f in files('gfx/entities','**/*.asset'):
     s=read(f)
     for x in parse(s):
      if x.k!='entity':continue
      a=x.data(s)
      # Only pure aliases may be flattened. A clone can replace mesh, states or attachments.
      if 'name' in a and a.get('clone') and (x.cs or set(a)-{'name','clone'}):
       overrides.add(a['name'])
      if 'name' in a:assets[a['name']]=(a.get('clone',''),str(f.relative_to(U)).replace('\\','/'))
    for f in files(DB):
     s=read(f)
     for tag in parse(s):
      for host in tag.cs:
       for x in host.cs:
        if x.k!='pool':continue
        a=x.data(s);pools.append((tag.k,host.k,x.ls(s,'models'),x.ls(s,'icons'),a.get('weight','1'),' '.join(x.ls(s,'sub_units')),f.name,s.count('\n',0,x.a)+1))
    if evidence is not None:
     evidence['definitions']=defaultdict(list)
    for f in files('interface','**/*.gfx'):
     s=read(f)
     if evidence is not None:
      clean=re.sub(r'#[^\r\n]*','',s)
      for block in re.finditer(r'(?is)\bspritetype\s*=\s*\{([^{}]*)\}',clean):
       fields={k.lower():v for k,v in re.findall(r'(\w+)\s*=\s*"?([^"\s{}]+)',block[1])}
       name=fields.get('name','').lower()
       if name and fields.get('texturefile') and fields.get('noofframes','1')=='1':
        evidence['definitions'][name].append((fields['texturefile'].replace('\\','/'),f.relative_to(U).as_posix(),clean.count('\n',0,block.start())+1))
    for lang in ['english','simp_chinese']:
     dic={}
     for f in files('localisation/'+lang,'**/*.yml'):
      dic.update(re.findall(r'(?m)^\s*([\w.-]+):\d*\s*"([^"]+)"',read(f)))
     langs[lang]=dic
    FAM={'modern_tank_chassis':'modern_armor','heavy_tank_chassis':'heavy_armor','light_tank_chassis':'light_armor','medium_tank_chassis':'medium_armor','para_tank_chassis':'medium_armor','wheeled_tank_chassis':'medium_armor','super_heavy_tank_chassis':'heavy_armor','amphibious_tank_chassis':'amphibious_armor','helicopter_airframe':'helicopter_fighter','helicopter_naval_airframe':'helicopter_nav_bomber','mechanized_equipment':'mechanized','amechanized_equipment':'mechanized','heavy_mechanized_equipment':'mechanized','armored_car_equipment':'armored_car','motorized_equipment':'motorized','motorized_rocket_equipment':'motorized','amphibious_mechanized_equipment':'amphibious_mechanized','transport_helicopter_equipment':'infantry','small_plane_airframe':'fighter','cv_small_plane_airframe':'cv_fighter','medium_plane_airframe':'tac_bomber','large_plane_airframe':'strat_bomber'}
    dups={}
    role_sources={}
    variants={}
    for xfile in ['x_tank_chassis.txt','x_plane_airframes.txt']:
     s=read(U/'common/units/equipment'/xfile)
     for x in parse(s)[0].cs:
      if x.sub('variant_name'):variants.update(x.sub('variant_name').data(s))
      parent=x.data(s).get('archetype')
      if parent not in FAM or x.data(s).get('only_duplicate_archetype')=='yes':continue
      matches=[(u,sp) for u,(sp,need) in sprites.items() if x.k in need and 'support' not in u]
      if matches:
       dups[x.k]=parent
       role_sources[x.k]=xfile
       FAM[x.k]=matches[0][1]
    roles={}
    for h,(f,d) in eq.items():
     family=d.get('archetype')
     if family not in FAM or family in dups or not re.fullmatch(family+r'_\d+',h):continue
     if not tech.get(h):continue
     entry=next((v for v in tech[h] if v[0] in ('NSB_armor.txt','bba_air_techs.txt')),tech[h][0])
     if not entry[2].isdigit():continue
     for role in [family]+[t for t,v in dups.items() if v==family]:
      k=h.replace(family,role,1)
      roles[k]=(h,role,FAM[role],int(entry[2]),entry[0],entry[1],d.get('visual_level',''))
    if catalog_only:
     catalog={}
     for equipment,(base,role,sprite,year,tech_file,technology,level) in sorted(roles.items()):
      family=eq[base][1]['archetype']
      entry=catalog.setdefault(role,dict(family=family,sprite=sprite,tiers=[]))
      entry['tiers'].append(dict(year=year,technology=technology,equipment=equipment,base=base,
          parent=eq[base][1].get('parent',''),level=level,tech_file=tech_file,equipment_file=eq[base][0]))
     for row in catalog.values():row['tiers'].sort(key=lambda t:(t['year'],t['equipment']))
     if evidence is not None:evidence.update(pools=pools,assets=assets,roles=roles,variants={h:variants.get(h) or d.get('derived_variant_name') or d.get('variant_name') for h,(_,d) in eq.items()}|variants)
     return catalog
    def info(k):
     if k in roles:return (roles[k][3],roles[k][5])
     if k in tech:return (tech[k][0][2],tech[k][0][1])
     return (eq.get(k,('',{}))[1].get('year',''),'')
    # Count common fallback families by root, but emit the nearest customized clone.
    def real(m, *, preserve=False):
     seen=set()
     while m in assets and assets[m][0] and not (preserve and m in overrides):
      if m in seen:raise ValueError('UTT entity clone cycle: '+m)
      seen.add(m);m=assets[m][0]
     return m
    def source(m):
     visited=set()
     while m in assets and assets[m][0] and m not in overrides and ('named_' in assets[m][1] or re.match(r'^[A-Z0-9]{3}_.+_\d{3}_entity$',m)):
      if m in visited:raise ValueError('UTT entity clone cycle: '+m)
      visited.add(m)
      m=assets[m][0]
     return m
    aliases=defaultdict(list)
    for h,(k,role,sp,yr,tf,te,vl) in roles.items():
     if vl and int(vl)>=100:
      aliases[sp+'_'+vl].append(h)
      if role.endswith('_aa_chassis'):aliases[sp.replace('_brigade','_support')+'_'+vl].append(h)
      if role=='helicopter_airframe':aliases['medium_armor_'+vl].append(h)
      if role=='light_tank_chassis':aliases['infantry_'+vl].append(h)
    E=Path('common/units/equipment')
    T=Path('common/technologies')
    variants={}
    for file in ['x_plane_airframes.txt','x_tank_chassis.txt']:
     s=read(U/E/file)
     for x in parse(s)[0].cs:
      if x.sub('variant_name'):variants.update(x.sub('variant_name').data(s))
    def key(h):
     if h.startswith('helicopter_land_naval_airframe_'):return 'hm_'+h
     if h in variants:return variants[h]
     if h in eq:return eq[h][1].get('derived_variant_name',eq[h][1].get('variant_name',h))
     return h.replace('modern_tank_artillery_chassis','uttnh_named_modern_artillery').replace('heavy_tank_artillery_chassis','uttnh_named_heavy_artillery').replace('chassis','equipment')
    def stem(m):return re.sub(r'(_entity|_icon|\.dds)+$','',m.split('/')[-1].lower())
    freq=defaultdict(set)
    for t,h,ms,ii,w,r,f,l in pools:
     for m in ms:freq[h,real(m)].add(t)
    for a in assets:
     if a[3:4]=='_' and a[4:-7] in aliases:
      for h in aliases[a[4:-7]]:freq[h,real(a)].add(a[:3])
    # Restore the installed game's selectors on common frames. UTT remaps modern _1
    # to a different 1950 tech, which has its own dated E registrations.
    native={}
    for fname in ['tank_chassis.txt','plane_airframes.txt']:
     s=read(G/E/fname)
     for top in parse(s):
      if top.k!='equipments':continue
      for x in top.cs:
       if x.k not in roles or x.k=='modern_tank_chassis_1':continue
       native[x.k]=x.data(s)
    stock_pools={DB/x.name for x in (G/DB).glob('*.txt') if (U/DB/x.name).is_file()}
    stock_entities=set()
    for folder in [G/'gfx/entities',G/'dlc']:
     for f in folder.rglob('*.asset'):
      if 'entities' in f.parts:stock_entities.update(re.findall(r'\bname\s*=\s*"?(\w+_entity)\b',read(f)))
    stock_variants={}
    s=read(G/E/'x_plane_airframes.txt')
    for x in parse(s)[0].cs:
     if x.sub('variant_name'):stock_variants.update(x.sub('variant_name').data(s))
    def role_fields(x,s,changes):
     if not x.sub('variant_name'):return
     v=x.sub('variant_name')
     for h,old in v.data(s).items():
      if h not in roles or roles[h][0] not in native:continue
      m=re.search(r'(?m)^[ \t]*'+h+r'\s*=\s*('+old+r')\b',v.src(s))
      if h in stock_variants:changes.append((v.a+m.start(1),v.a+m.end(1),stock_variants[h]))
      else:changes.append((v.a+m.start(),v.a+m.end(),''))
    def restore(x,s,changes,options):
     for field in ('visual_level','derived_variant_name','variant_name'):
      m=re.search(r'(?m)^[ \t]*'+field+r'[ \t]*=[ \t]*("[^"]*"|[^\s#{}]+)',x.src(s))
      if m and field in options:changes.append((x.a+m.start(1),x.a+m.end(1),options[field]))
      elif m:changes.append((x.a+m.start(),x.a+m.end(),''))
      elif field in options:changes.append((x.i,x.i,'\n\t\t'+field+' = '+options[field]))
    def disabled_keys(out):
     # Keep aliases that are explicitly consumed by an unmodified registration.
     pure={f for k,(c,f) in assets.items() if 'zz_uttnh_named_' in f or 'origin_spaa_names' in f}
     used=set(c for _,(c,f) in assets.items() if f not in pure)
     for path in files(DB):
      txt=out.get(DB/path.name,read(path))
      used.update(re.findall(r'\b\w+_entity\b',txt))
     for f in sorted(pure):
      selected=[n for n,(c,p) in assets.items() if p==f]
      assert all(assets[n][0] for n in selected)
      if overrides.intersection(selected):raise ValueError("UTT alias file has custom entities: "+str(f))
      retain=set(selected)&used
      assert not retain&{'USA_fighter_entity','USA_cv_fighter_entity','USA_tac_bomber_entity','fighter_entity','cv_fighter_entity'}
      out[Path(f)]='# Suppress UTT automatic sprite fallbacks and old level registrations.\n'+''.join('entity = { name = "'+n+'" clone = "'+real(n,preserve=True)+'" }\n' for n in sorted(retain))
     f=Path('gfx/entities/inf/UTNH_units_infantry.asset')
     txt=read(U/f)
     for x in reversed(parse(txt)):
      if x.k=='entity' and x.data(txt).get('name') in stock_entities:txt=txt[:x.a]+txt[x.b:]
     out[f]=txt
    def emit_aliases(emit,kind,items,shared=()):
     groups=defaultdict(list)
     # Preserve the reviewed order: main aliases first, shared appearances in registration order.
     for alias in [*sorted(items.keys()-set(shared)),*shared]:
      target=items[alias]
      root=real(target,preserve=True)
      assert root in assets and (not assets[root][0] or root in overrides) and root not in stock_entities,(alias,root)
      group=Path(assets[root][1]).parent
      assert alias not in stock_entities,alias
      if alias in shared:groups[group].append('\n')
      groups[group].append(f'entity = {{ name = "{alias}" clone = "{root}" }}\n')
     for group,lines in groups.items():emit(group/('zzzz_hm_'+kind+'.asset'),''.join(lines))
    def fill_keys(local):
     names={'light_tank_chassis':'轻型坦克底盘','medium_tank_chassis':'中型坦克底盘','heavy_tank_chassis':'重型坦克底盘','modern_tank_chassis':'现代坦克底盘','para_tank_chassis':'空降坦克底盘','wheeled_tank_chassis':'轮式坦克底盘','small_plane_airframe':'小型机身','cv_small_plane_airframe':'舰载小型机身','medium_plane_airframe':'中型机身','large_plane_airframe':'大型机身','helicopter_airframe':'直升机机身','helicopter_naval_airframe':'海军直升机机身','transport_helicopter_equipment':'运输直升机'}
     for h,(k,ro,sp,y,tf,te,vl) in roles.items():
      if k in native:continue
      family=roles[k][1]
      if family not in names:continue
      n=names[family].replace('底盘','') if k!=h else names[family]
      for part,role in [('tank_aa','自行防空'),('tank_artillery','自行火炮'),('tank_destroyer','歼击车'),('_cas_','近距支援'),('_naval_bomber','海军轰炸'),('_naval_','海军型'),('_fighter_','战斗型'),('_scout_','侦察型'),('_maritime_','海上巡逻'),('_suicide_','特攻型')]:
       if part in ro and k!=h:n+=' · '+role;break
      for q in {h,key(h),key(h).replace('uttnh_named_heavy_artillery','heavy_tank_artillery_equipment')}:
       if q not in langs['simp_chinese'] and (q==h or q.startswith(('uttnh_named','hm_helicopter','heavy_tank_artillery_equipment'))):
        local['simp_chinese'][q]=f'{n}（{y}）'
       if q not in langs['english']:local['english'].setdefault(q,ro.replace('_',' ').title()+f' ({y})')


    direct=defaultdict(set)
    rows=registration_targets(state,roles,native,assets,U,direct)
    # A pure clone is the same appearance. Keep countries, tiers, roles and material overrides distinct.
    unique={}
    for row in rows:
     ident=(row['t'],row['h'],row['sp'],real(row['m'],preserve=True))
     prev=unique.get(ident)
     if prev is None:
      unique[ident]=row
      continue
     if row['main']:prev,row=row,prev
     for field in ('icon','production'):
      if row[field] and prev[field] and row[field]!=prev[field]:
       raise ValueError('同一外观存在不同图标，请核对 '+str(ident))
      prev[field]=prev[field] or row[field]
     prev['explicit'] |= row['explicit']
     prev.setdefault('merged_uids',[]).extend([row['uid'],*row.get('merged_uids',[])])
     unique[ident]=prev
    rows=list(unique.values())
    M=majors+sorted({a['t'] for a in rows}-set(majors))
    out={}
    def emit(f,s):
     f=Path(f)
     assert f not in out and '..' not in f.parts and not f.is_absolute(),f
     out[f]=s
    def edits(s,changes):
     last=len(s)
     for a,b,v in sorted(changes,reverse=True):
      assert b<=last and a<=b
      s=s[:a]+v+s[b:];last=a
     return s
    def patch(f,s,changes):
     if changes:emit(f,('\ufeff' if (U/f).read_bytes().startswith(b'\xef\xbb\xbf') else '')+edits(s,changes))
    def fmt(name,clone):return f'entity = {{ name = "{name}" clone = "{clone}" }}\n'
    managed={a['k'] for a in rows if a['main']}
    assert managed.isdisjoint(native),managed&native.keys()
    quiet={v[0] for v in roles.values() if int(v[-1] or 0)>=100}-managed-native.keys()
    from hio4_defaults import high_levels
    hi,bybase=high_levels(roles,managed)
    extra=defaultdict(dict); grants=defaultdict(set);role_helpers={}
    low=set();entities={};local={lang:{} for lang in langs}
    def label(lang,k,v):
     d=local[lang]
     if k in d:assert d[k]==v,(k,d[k],v)
     d[k]=v
    def register(t,s,l,m):
     alias=f'{t}_{s}_{l}_entity'
     assert alias not in entities and alias not in assets,(alias,m)
     entities[alias]=m
     return alias
    family_by_uid={m["model_uid"]:m.get("family_uid") for m in state["models"]}
    shared_levels={};shared_aliases={};shared_labels={lang:{} for lang in langs}
    def role_helper(a,l):
     # Direct E picker under the existing role, never duplicate a numbered base.
     ro=a['role'];hh=f'{ro}_hme{l}';nk='hm_name_'+hh
     if role_helpers.setdefault(hh,(ro,l,a['y'],nk))!=(ro,l,a['y'],nk):
      raise ValueError('派生辅助装备等级冲突 '+hh)
     grants[a['tf'],a['te'],a['t'],a['y']].add(hh)
     return l,hh,nk
    def unique_helper(a):
     k=a['k'];fam=eq[k][1]['archetype'];ro=a['role'];t=a['t']
     primary=next((x for x in rows if x['t']==t and x['h']==a['h'] and x['main']),None)
     def series(m):return re.sub(r'_(grey|gray|woodland|camouflage|green|desert|summer|winter)$','',stem(m))
     related=primary and (series(primary['m'])==series(a['m']) or (
         family_by_uid[a['uid']] and family_by_uid[primary['uid']]==family_by_uid[a['uid']]))
     slots=list(range(1,10)) if related else []
     for off in slots+list(range(10,100,10))+[n for n in range(11,100) if n%10]:
      l=a['y']%100*100+off
      if any((t,sp,l) in low or f'{t}_{sp}_{l}_entity' in assets for sp in bybase[k]):continue
      low.update((t,sp,l) for sp in bybase[k]);break
     else:raise ValueError(a)
     if a['h']!=k:return role_helper(a,l)
     base=f'{fam}_hm{l}'
     extra[k][base]=l
     hh=f'{ro}_hm{l}'
     nk='hm_name_'+base
     grants[a['tf'],a['te'],t,a['y']].add(hh)
     return l,hh,nk
    rows.sort(key=lambda a:(M.index(a['t']),a['role'],a['y'],not a['main'],a.get('order_name',a['name'])))
    # Distinct appearances can share an English label on one chassis.
    en_names=Counter((a['t'],a['h'],a['name']) for a in rows)
    zh_names=Counter((a['t'],a['h'],a['zh']) for a in rows)
    occurrence=Counter()

    for a in rows:
     t=a['t'];h=a['h'];k=a['k'];ro=a['role'];m=a['m']
     if not a['main']:l,hh,nk=unique_helper(a)
     elif h!=k:
      # Keep the high helper definition for the gallery, but never unlock it
      # alongside the native numbered variant. A same-level grant loses the year bonus.
      l,hh,nk=role_helper(a,hi[k])
      if (a['tf'],a['te']) not in special:
       shared=l-80000
       if not 10000<=shared<20000:raise ValueError(f'Invalid shared visual level {shared}')
       shared_key=f'{ro}_hme{shared}'
       shared_levels[hh]=shared_key
       alias=register(t,a['sp'],shared,m)
       shared_aliases[alias]=m
       a['shared_picker']=dict(grant=shared_key,hidden="",level=shared,aliasname=alias,nk='hm_name_'+shared_key)
       a['native_hidden']=not any(f==a['tf'] and te==a['te'] for f,te,_ in tech.get(h,()))
     else:l,hh,nk=hi[k],h,key(h)
     nk=nk.replace('uttnh_named_heavy_artillery','heavy_tank_artillery_equipment')
     a.update(level=l,grant=hh,nk=nk,aliasname=register(t,a['sp'],l,m))
     if ro.endswith('_aa_chassis'):register(t,a['sp'].replace('_brigade','_support'),l,m)
     if ro=='helicopter_airframe' and f"{t}_medium_armor_{a['vl']}_entity" in assets:register(t,'medium_armor',l,m)
     if ro=='light_tank_chassis' and f"{t}_infantry_{a['vl']}_entity" in assets:register(t,'infantry',l,m)
     for lang in local:
      use_zh=label_language(pr['model_import'],'zh' if lang=='simp_chinese' else 'en')=='zh'
      title=a['zh'] if use_zh else a['name']
      if use_zh and zh_names[t,h,title]>1:
       occurrence[lang,t,h,title]+=1
       title+=f'（外观 {occurrence[lang,t,h,title]}）'
      if not use_zh and en_names[t,h,title]>1:
       occurrence[lang,t,h,title]+=1
       title+=f' (Appearance {occurrence[lang,t,h,title]})'
      full=localized_name(dict(author=a['author'],name_en=title,name_zh=title),t,'zh' if use_zh else 'en',year=a['y'],options=pr['model_import'])
      label(lang,t+'_'+nk,full);label(lang,t+'_'+nk+'_short',full)
      if hh!=h:
       local[lang].setdefault(hh,hh);local[lang].setdefault(nk,hh)
      if a['main'] and hh!=h:
       for suffix in ('','_short'):
        label(lang,t+'_'+key(h)+suffix,full)
        label(lang,t+'_'+h+suffix,full)
      if not a['main'] or a['icon'] or a.get('production'):
       label(lang,t+'_'+hh,full);label(lang,t+'_'+hh+'_short',full)
      if 'shared_picker' in a:
       pick=a['shared_picker']
       for field in ('nk','grant'):
        for suffix in ('','_short'):
         shared_labels[lang][t+'_'+pick[field]+suffix]=full
      if lang=='simp_chinese':a['title']=full
      if lang=='english':a['title_en']=full
    emit_aliases(emit,'named',entities,shared_aliases)
    compat={};bulk=[];common=[]
    def repeated(t,h,m):
     # Keep explicit tag sources even when other countries reuse them.
     return len(freq[h,real(m)]-{'default'})>=15 and not any(q.lower().startswith(t.lower()+'_') for q in (source(m),real(m)))

    for m in assets:
     if m[:3] in M or m[3:4]!='_' or not m.endswith('_entity'):continue
     for h in aliases.get(m[4:-7],[]):
      k=roles[h][0]
      if k not in hi:continue
      if repeated(m[:3],h,m):
       bulk.append((m[:3],h,m,real(m),len(freq[h,real(m)]-{'default'})));continue
      # No wrapper clones around DLC/vanilla fallback aliases.
      if real(m) not in assets or real(m) in stock_entities:continue
      new=m.rsplit('_',2)[0]+'_'+str(hi[k])+'_entity'
      assert new not in assets and compat.setdefault(new,m)==m
    emit_aliases(emit,'compat',compat)
    enum=set()
    def helper(x,s,k,new,l):
     d=eq[k][1];fam=d['archetype']
     assert new not in enum,new
     enum.add(new)
     for ro,fa in dups.items():
      if fa==fam:enum.add(new.replace(fam,ro,1))
     data=x.src(s).replace(k,new,1)
     data=re.sub(r'(?m)^[ \t]*(?:visual_level|abbreviation|derived_variant_name|variant_name|is_buildable)\s*=\s*(?:"[^"]*"|[^\s#{}]+)[ \t]*','',data)
     head=f'\n\t\tvisual_level = {l}\n\t\tabbreviation = "hm{len(enum)}"\n\t\tis_buildable = no\n'
     if 'airframe' in fam or 'chassis' in fam:head+=f'\t\tderived_variant_name = hm_name_{new}\n'
     return '\n\t'+data.replace('{','{'+head,1)
    touched=set()
    for file in sorted({eq[k][0] for k in set(hi)|set(native)|quiet|set(extra)}):
     f=E/file;s=read(U/f);changes=[]
     for top in parse(s):
      if top.k!='equipments':continue
      for x in top.cs:
       k=x.k
       if k in extra:changes.append((x.b,x.b,''.join(helper(x,s,k,new,l) for new,l in extra[k].items())))
       if k in native:
        restore(x,s,changes,native[k])
        continue
       if k in quiet:
        restore(x,s,changes,{});continue
       if k not in hi:continue
       touched.add(k)
       hit=re.search(r'(?m)^[ \t]*visual_level\s*=\s*(\d+)',x.src(s))
       if hit:changes.append((x.a+hit.start(1),x.a+hit.end(1),str(hi[k])))
       else:changes.append((x.i,x.i,f'\n\t\tvisual_level = {hi[k]}'))
     patch(f,s,changes)
    assert touched==set(hi),set(hi)-touched
    f=E/'x_plane_airframes.txt';s=read(U/f);changes=[]
    for x in parse(s)[0].cs:
     role_fields(x,s,changes)
     node=x.sub('variant_name')
     if x.k=='helicopter_land_naval_airframe':
      for h,old in node.data(s).items():
       m=re.search(r'\b'+h+r'\s*=\s*('+old+r')\b',node.src(s))
       changes.append((node.a+m.start(1),node.a+m.end(1),key(h)))
       for lang in local:
        label(lang,key(h),'$'+old+'$')
        for t in M:
         if t+'_'+key(h) not in local[lang]:label(lang,t+'_'+key(h),'$'+(t+'_'+old if t+'_'+old in langs['english'] else old)+'$')
    if role_helpers:
     blocks=[]
     picker_defs=sorted(role_helpers.items())
     for high,low_key in shared_levels.items():
      ro,l,y,_=role_helpers[high]
      if low_key in role_helpers:raise ValueError('Shared picker collision '+low_key)
      picker_defs.append((low_key,(ro,l-80000,y,'hm_name_'+low_key)))
     for hh,(ro,l,y,nk) in picker_defs:
      enum.add(hh)
      blocks.append(f'\t{hh} = {{\n\t\tarchetype = {ro}\n\t\tyear = {y}\n\t\tis_buildable = no\n\t\tvisual_level = {l}\n\t\tvariant_name = {nk}\n\t\tderived_variant_name = {nk}\n\t}}\n')
     # The engine resolves archetype references while reading each equipment file.
     picker_file='zz_hm_role_pickers.txt'
     for role in {entry[0] for entry in role_helpers.values()}:
      owner=role_sources.get(role)
      if not owner or picker_file.casefold() <= owner.casefold():
       raise ValueError(f'Role must load before picker: {role} ({owner} -> {picker_file})')
     emit(E/picker_file,'equipments = {\n'+''.join(blocks)+'}\n')
    patch(f,s,changes)
    f=E/'x_tank_chassis.txt'
    s=read(U/f)
    emit(f,s.replace('"heavy_tank_artillery_chassis" "uttnh_named_heavy_artillery"','"chassis" "equipment"'))
    f=Path('common/script_enums.txt');s=read(U/f)
    node=next(x for x in parse(s) if x.k=='script_enum_equipment_bonus_type')
    shared_keys=set(shared_levels.values())
    enum_order=[]
    for item in sorted(enum-shared_keys):
     enum_order.append(item)
     if item in shared_levels:enum_order.append(shared_levels[item])
    patch(f,s,[(node.i,node.i,''.join('\n\t'+x for x in enum_order))])
    hidden=['technologies = {\n'];triggers=defaultdict(lambda:defaultdict(list));hkeys={}
    # Substitute grants per country and technology, keeping native unlocks in the
    # host technology unless the host omits the numbered equipment.
    replacements=defaultdict(dict)
    for row in rows:
     if 'shared_picker' not in row:continue
     route=(row['tf'],row['te'],row['t'],row['y'])
     keys=[row['h']] if row['native_hidden'] else []
     keys.append(row['shared_picker']['grant'])
     replacements[route][row['grant']]=keys
    for i,((tf,te,t,y),lst) in enumerate(sorted(grants.items())):
     tk=f'hm_visual_{t.lower()}_{y}_{i}'
     hkeys[tf,te,t,y]=tk
     assert lst<=enum
     replace=replacements[tf,te,t,y]
     ordered=[k for item in sorted(lst) for k in replace.get(item,[item])]
     hidden.append(f'\t{tk} = {{\n\t\tallow = {{ always = no }}\n\t\tresearch_cost = 1\n\t\tstart_year = {y}\n\t\tai_will_do = {{ factor = 0 }}\n\t\tenable_equipments = {{ ' + ' '.join(ordered)+' }\n\t}\n')
     triggers[tf][te].append(f'\n\t\t\t\tif = {{ limit = {{ tag = {t} }} set_technology = {{ {tk} = 1 popup = no }} }}')
     for lang in local:label(lang,tk,f'UTT {t} {y}')
    emit(T/'zz_hm_visual_unlocks.txt',''.join(hidden)+'}\n')
    for file,items in triggers.items():
     f=T/file;s=read(U/f);changes=[]
     for top in parse(s):
      if top.k!='technologies':continue
      for x in top.cs:
       if x.k not in items:continue
       effect='\n\t\t\thidden_effect = {'+''.join(items.pop(x.k))+'\n\t\t\t}\n'
       sub=x.sub('on_research_complete')
       if sub:changes.append((sub.b-1,sub.b-1,effect+'\t\t'))
       else:changes.append((x.b-1,x.b-1,'\n\t\ton_research_complete = {'+effect+'\t\t}\n\t'))
     assert not items,items
     patch(f,s,changes)
    fill_keys(local)
    for lang,labels in local.items():
     shared_text=''.join(' '+k+':0 '+json.dumps(v,ensure_ascii=False)+'\n' for k,v in shared_labels[lang].items())
     emit(f'localisation/{lang}/replace/zzzz_hm_l_{lang}.yml','\ufeffl_'+lang+':\n'+''.join(' '+k+':0 '+json.dumps(v,ensure_ascii=False)+'\n' for k,v in sorted(labels.items()))+('\n'+shared_text if shared_text else ''))
    # Only override UTT registrations. Keep the separate German HQ rule with its DLC condition.
    from hio4_chassis_icons import emit_sprite_defaults
    defaults=production_defaults(rows)
    # Bind the actual host variant, never a low-level helper or a research key.
    derived={h:key(h).replace('uttnh_named_heavy_artillery','heavy_tank_artillery_equipment')
             for h in roles if roles[h][0] not in native and
             (h in variants or h in eq or h.startswith('helicopter_land_naval_airframe_'))}
    align_variant_art(rows,defaults,derived)

    sources=((p.relative_to(U).as_posix(),p) for p in files('interface','**/*.gfx'))
    emit_sprite_defaults(defaults,sources,'hm_majors',lambda f,b:emit(f,b.decode('utf8')))
    gallery=native_gallery(rows)
    if gallery:
     emit('interface/hm_technology_gallery.gfx','spriteTypes = {\n'+''.join(
      '    spriteType = { name = "'+k+'" texturefile = "'+v+'" }\n'
      for k,v in sorted(gallery.items()))+'}\n')
    managed_icons=gallery_scopes(rows,roles)
    audit=[]
    for path in files(DB):
     f=DB/path.name;s=read(path);changes=[];counts=Counter()
     if f in stock_pools:
      emit(f,(G/f).read_bytes().decode('utf-8'))
      continue
     for scope in parse(s):
      t=scope.k
      for host in scope.cs:
       h=host.k
       if h=='infantry_equipment_7' and t=='GER':continue
       for x in host.cs:
        if x.k!='pool':continue
        mod=x.sub('models');ico=x.sub('icons')
        if t not in M+['default']:
         if not mod:continue
         original=x.ls(s,'models')
         removed=[m for m in original if repeated(t,h,m)]
         if not removed:continue
         common.extend((t,h,m,real(m),len(freq[h,real(m)]-{'default'}),path.name) for m in removed)
         counts['bulk']+=len(removed)
         keep=[m for m in original if m not in removed]
         if keep:changes.append((mod.a,mod.b,'models = { '+' '.join(keep)+' }'))
         elif ico:changes.append((mod.a,mod.b,''))
         else:changes.append((x.a,x.b,''))
         continue
        stripico=managed_icons(t,h)
        if t=='CHI' and ico and not stripico:
         # Remove only the two stale icon links, even inside a mixed pool.
         icons=x.ls(s,'icons')
         keep=[i for i in icons if i.rsplit('/',1)[-1] not in ('china_ptz89_icon.dds','china_ztz_88a_icon.dds')]
         if not keep and icons:stripico=True
         elif keep!=icons:
          changes.append((ico.a,ico.b,'icons = { '+' '.join(keep)+' }'))
          counts['icons']+=len(icons)-len(keep)
        if not mod and not (ico and stripico):continue
        if mod:counts['public' if t=='default' else 'national']+=len(x.ls(s,'models'))
        if stripico and ico:counts['icons']+=len(x.ls(s,'icons'))
        if ico and not stripico:
         changes.append((mod.a,mod.b,''))
        else:changes.append((x.a,x.b,''))
     if changes:
      # Strip emptied pool containers. Retain all untouched siblings and scoped metadata.
      cleaned=edits(s,changes)
      for n in range(2):
       blank=[(x.a,x.b,'') for x in walk(parse(cleaned)) if not x.cs and not x.body(cleaned).strip() and x.k not in ('icons','models','sub_units','limit')]
       cleaned=edits(cleaned,blank)
      changes=[(0,len(s),cleaned)]
      patch(f,s,changes)
      audit.append((path.name,counts['public'],counts['national'],counts['icons'],counts['bulk']))
    # Shared hull pools have no tag-specific assignment or E auxiliary type.
    navy=shared_pools(state,assets)
    chunks=[]
    # Resolve overlays first. Stock WWII tiers and DLC packs can pin the
    # picker even when none of the new tiers have an explicit pool.
    sources={DB/file.name:file for root in [G,*sorted((G/'dlc').glob('dlc*')),U]
             for file in (root/DB).glob('*.txt')}
    for f,file in sources.items():
     content=out[f] if f in out else read(file)
     removals=[]
     for scope in parse(content):
      for host in scope.cs:
       if not managed_icons(scope.k,host.k):continue
       for pool in host.cs:
        if pool.k!='pool':continue
        icon=pool.sub('icons')
        if not icon:continue
        target=icon if pool.ls(content,'models') else pool
        removals.append((target.a,target.b,''))
     if removals:
      cleaned=edits(content,removals)
      for _ in range(2):
       cleaned=edits(cleaned,[(n.a,n.b,'') for n in walk(parse(cleaned))
         if not n.cs and not n.body(cleaned).strip() and n.k not in ('icons','models','sub_units','limit')])
      out[f]=cleaned
    if navy:
     chunks.append('default = {\n')
     for (h,weight,scope),entities_for_hull in sorted(navy.items()):
      from hio4_utt_icon_match import shared_ship_icon
      ship_icon=shared_ship_icon(state,h,entities_for_hull)
      art=f' icons_weight = 0.001 icons = {{ {ship_icon} }}' if ship_icon else ''
      models_for_hull=' '.join(sorted(entities_for_hull))
      chunks.append(f'\t{h} = {{ pool = {{ weight = {weight} {scope}models = {{ {models_for_hull} }}{art} }} }}\n')
     chunks.append('}\n')
    for (tag,host),items in sorted(direct.items()):
     chunks.append(tag+' = { '+host+' = { pool = { weight = 0.001 models = { '+' '.join(sorted(items))+' } } } }\n')
    emit(DB/'hm_majors_icons_and_ships.txt',''.join(chunks))
    disabled_keys(out)
    def balance(s):
     n=0
     for m in pat.finditer(s):
      if m[0][0] not in '#"':n+=-1 if m[0]=='}' else 1
      if n<0:return n
     return n

    for f,data in out.items():
     if f.suffix=='.yml':assert data.startswith('\ufeff')
     elif '\ufffd' in data or balance(data):raise ValueError('UTT 文件内容无效 '+str(f))
    for a in rows:
     a['hidden']='' if a['grant']==a['h'] else hkeys[a['tf'],a['te'],a['t'],a['y']]
     if 'shared_picker' in a:
      a['shared_picker']['hidden']=a['hidden']
      if not a.pop('native_hidden'):a['hidden']=''
      a['grant']=a['h']
      a['nk']=key(a['h']).replace('uttnh_named_heavy_artillery','heavy_tank_artillery_equipment')
    return out,rows


def shared_pools(state,assets):
    from hio4_tier_plan import catalog,project_plan
    positions=catalog('utt')
    schedule=project_plan(state)
    active={d['model_uid'] for d in state['deployments'] if d.get('enabled',True) and not d.get('deleted') and d['game_tag']=='GEN'}
    pools=defaultdict(set)
    for model in state['models']:
        uid=model['model_uid']
        reg=model.get('registration_record',{})
        if model.get('deleted') or uid not in active or reg.get('类别') not in ('海军国家池','海军通用池'):
            continue
        hull=reg['船体族']
        info=positions.get(hull,{})
        entity=model['source_entity']
        if hull=='ship_hull_light':
            allowed=info.get('shared_entities',{}).get(reg.get('具体装备'),[])
            if entity not in allowed or entity not in assets:
                raise ValueError('UTT 通用池缺少已登记的实体 '+entity)
            target=schedule.get((uid,'GEN',hull),{}).get('equipment')
            if target not in {tier['equipment'] for tier in info['tiers']}:
                raise ValueError('请核对轻型船体的科技年份 '+entity)
            pools[hull,'0.001',''].add(entity)
        elif info.get('pool')==entity:
            pools[hull,info['weight'],''].add(entity)
        else:
            raise ValueError('Invalid UTT naval assignment: '+hull)
    return pools


def gallery_scopes(rows,roles):
    """Match the whole numbered family, including earlier unregistered tiers."""
    scopes=defaultdict(set)
    for row in rows:
        if not (row.get('icon') or row.get('production')):continue
        base,role=roles[row['h']][:2]
        families={role,re.sub(r'_\d+$','',base)}
        for tag in (row['t'],'default'):
            scopes[tag].update(families)
    return lambda tag,h: re.sub(r'_\d+$','',h) in scopes.get(tag,())


def native_gallery(rows):
    """The host sprite is already emitted by production_defaults."""
    sprites={}
    for row in rows:
        if not row.get('icon'):continue
        name='GFX_'+row['t']+'_'+row['grant']+'_medium'
        row['gallery_gfx']=name
        if row['main'] and row.get('production_gfx')==name:continue
        if sprites.setdefault(name,row['icon'])!=row['icon']:
            raise ValueError('同一装备重复指定图标 '+name)
    return sprites


def align_variant_art(rows,defaults,derived):
    from hio4_defaults import production_key
    owners=Counter(v for v in derived.values() if v)
    for row in rows:
        variant=derived.get(row['h'])
        if (not variant or owners[variant]!=1 or variant==row['h'] or
                variant in derived or not re.fullmatch(r'[A-Za-z0-9_]+',variant)):
            continue
        if not row.get('production_texture'):continue
        alias=production_key(row['t'],variant)
        art=row['production_texture']
        if defaults.setdefault(alias,art)==art:
            row['variant_gfx']=alias


def production_defaults(rows):
    from hio4_defaults import production_key
    defaults={}
    manual={}
    for row in rows:
        path=row.get('production')
        if not path:continue
        name=production_key(row['t'],row['h'])
        target=manual if row['explicit'] else defaults
        if target.setdefault(name,path)!=path:
            raise ValueError('同一底盘重复指定生产图标 '+name)
    defaults.update(manual)
    for row in rows:
        key=production_key(row['t'],row['h'])
        if key in defaults:
            row['production_gfx']=key
            row['production_texture']=defaults[key]
    return defaults


def export_utt(state,stage,ownership):
    out,rows=render(state)
    for r in rows:
        r.update(canonical_archetype=r['role'],archetype=r['role'],equipment=r['h'],derived_variant_name=r['nk'],visual_level=r['level'])
        # Keep the optional shared registration after the native mapping in exports.
        if 'shared_picker' in r:
            r['shared_picker']=r.pop('shared_picker')
    out[Path('mapping/chassis_icons.json')]=json.dumps([dict(game_tag=r['t'],equipment=r['h'],texture=r['production_texture'],
        default_sprites=[r['production_gfx']]+([r['variant_gfx']] if r.get('variant_gfx') else []),icons_weight=r.get('iw'),model_uid=r['uid']) for r in rows
        if r.get('production') and r.get('production')==r.get('production_texture')],ensure_ascii=False,indent=2)
    out[Path('mapping/model_import.json')]=json.dumps(dict(method='auxiliary',trigger='technology',registrations=rows),ensure_ascii=False,indent=2)
    for f,content in out.items():
        dest=stage/f
        if not dest.resolve().is_relative_to(stage.resolve()) or dest.exists():
            raise ValueError('输出路径冲突 '+str(f))
        data=content.encode('utf8')
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
        ownership[f.as_posix()]=hashlib.sha256(data).hexdigest()
    verify_visuals(state,stage,rows,ownership)
    return ['Ultimate Tech Tree: New Horizons 3.0'],[]



def verify_visuals(state,stage,rows,ownership):
    """Compare preview definitions with the actual staged overlay, including file shadowing."""
    from hio4_preview_graph import PreviewGraph
    from hio4_source_scan import scalar
    pr=state['project']
    host=Path(pr['model_import']['host_path']).resolve()
    preview=PreviewGraph(host,[pr['game_root']])
    staged=PreviewGraph(stage)
    shadow={path.lower() for path in ownership}
    for key,defs in preview.index.items():
        for record in defs:
            if record['relative'].lower() not in shadow:
                staged.index.setdefault(key,[]).append(dict(record,layer=99999))
    staged.dependencies=preview.dependencies
    models={m['model_uid']:m for m in state['models']}
    appearances={a['appearance_uid']:a for a in state['appearances']}
    def signature(graph,entity):
        nodes=graph.effective_view('entity',entity)['nodes']
        mesh=scalar(nodes,'pdxmesh')
        def fields(items):
            return [(n['key'],fields(n['value']) if isinstance(n['value'],list) else n['value']) for n in items]
        body=fields([n for n in nodes if n['key'] not in ('name','clone')])
        shape=fields(graph.effective_view('pdxmesh',mesh)['nodes']) if mesh else None
        return mesh,body,shape
    report=[]
    checks=list(rows)
    registered={uid for row in rows for uid in (row['uid'],*row.get('merged_uids',()))}
    for row in rows:
        checks.extend(dict(row,uid=uid) for uid in row.get('merged_uids',()))
    pool_text=(stage/'gfx/interface/equipmentdesigner/graphic_db/hm_majors_icons_and_ships.txt').read_text('utf8')
    direct={n for body in re.findall(r'\bmodels\s*=\s*\{([^{}]*)\}',pool_text) for n in body.replace('"','').split()}
    for dep in state['deployments']:
        uid=dep['model_uid']
        if uid in registered or dep.get('deleted') or not dep.get('enabled',True):continue
        model=models.get(uid)
        if not model or model.get('deleted'):continue
        shared=dep.get('game_tag')=='GEN' and model.get('registration_record',{}).get('类别')=='海军通用池'
        if not (shared or model.get('enabled')):continue
        alias=model['source_entity']
        if alias not in direct:raise ValueError('Missing model in generated pools: '+alias)
        checks.append(dict(uid=uid,aliasname=alias,name=model['name_en']))
        registered.add(uid)
    checks.extend(dict(row,aliasname=row['shared_picker']['aliasname']) for row in rows if 'shared_picker' in row)
    graphs={(host,tuple(preview.dependencies)):preview}
    for row in checks:
        model=models[row['uid']]
        seen=set()
        while model.get('reuse_model_uid'):
            if model['model_uid'] in seen:raise ValueError('外观复用循环')
            seen.add(model['model_uid'])
            model=models[model['reuse_model_uid']]
        recipe=model.get('source_recipe') or {}
        ap=appearances.get(model.get('appearance_uid'),{})
        source=recipe.get('entity') or ap.get('source_entity') or (ap.get('model_binding') or {}).get('source_entity') or model['source_entity']
        alias=row['aliasname']
        root=Path(recipe.get('source_path') or host).resolve()
        deps=tuple(Path(path).resolve() for path in recipe.get('dependency_roots',preview.dependencies))
        key=(root,deps)
        if key not in graphs:graphs[key]=PreviewGraph(root,deps)
        expected=signature(graphs[key],source)
        actual=signature(staged,alias)
        if expected!=actual or model.get('source_mesh_override') not in (None,'',actual[0]):
            raise ValueError(f"预览与生成模型不一致 / Visual mismatch: {row['name']} · {source} ({expected[0]}) → {alias} ({actual[0]})")
        report.append(dict(model_uid=row['uid'],source=source,alias=alias,mesh=actual[0]))
    path='mapping/visual_check.json'
    data=json.dumps(report,ensure_ascii=False,indent=2).encode()
    (stage/path).write_bytes(data)
    ownership[path]=hashlib.sha256(data).hexdigest()
