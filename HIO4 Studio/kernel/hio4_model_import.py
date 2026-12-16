"""Compile model registrations against the effective game and gameplay host."""
from collections import defaultdict
from pathlib import Path
import re

from hio4_named_routes import KEY, blocks
from hio4_source_cutoff import span_edit
from hio4_source_scan import fields, parse, scalar, walk
from hio4_symbols import localized_name
import hio4_import_defaults as limits


UTT_WORKSHOP_ID = '3413890094'
LANGUAGES = ('english', 'simp_chinese')
DEFAULTS = dict(package_mode='patch', shield_game_models=False, shield_game_icons=False,
                designer_scope='selected', blank_designer=False, joint_medium_mask=False, joint_medium_tag='USA', shield_shared=True, add_icons=True, method='auxiliary', trigger='technology', event_timing='startup',
                add_models=True, shield_host=False, shield_icons=False, name_language='auto', name_format='[year] {name}',
                debug_names=False, host_kind='vanilla', host_path='')


def import_settings(record):
    options = {**DEFAULTS, **(record or {})}
    from hio4_symbols import check_name_format
    check_name_format(options['name_format'])
    for field, values in {
        'name_language': ('en','zh','auto'),
        'designer_scope': ('selected','modern','all'),
        'package_mode': ('patch','standalone'), 'method': ('auxiliary', 'hybrid', 'chassis_pool'), 'trigger': ('technology', 'event'),
        'event_timing': ('startup', 'research'), 'host_kind': ('vanilla', 'utt', 'custom'),
    }.items():
        if options[field] not in values:
            raise ValueError('未知模型导入设置：' + field)
    for field, default in DEFAULTS.items():
        if isinstance(default, bool) and type(options[field]) is not bool:
            raise ValueError('模型导入设置必须是开关：' + field)
    if options['host_kind'] == 'vanilla' and 'shield_game_models' not in (record or {}):
        options['shield_game_models'] |= options['shield_host']
        options['shield_game_icons'] |= options['shield_icons']
    if options['method'] != 'auxiliary':
        options['trigger'] = 'technology'
    options['joint_medium_mask'] &= options['host_kind'] == 'vanilla' and options['shield_game_models']
    if options['joint_medium_mask']:
        tag = str(options['joint_medium_tag']).strip().upper()
        if not re.fullmatch('[A-Z0-9]{3}', tag) or tag == 'GEN':
            raise ValueError('联合屏蔽需要三个字符的国家代码，例如 USA')
        options['joint_medium_tag'] = tag
    return options


def _entries(nodes, wrapper):
    return (node for group in blocks(nodes, wrapper) for node in group
            if node['key'] and isinstance(node['value'], list))


def _number(body, key, default=0):
    value = scalar(body, key)
    return int(value) if value and value.isdecimal() else default


def _registered_host(game, settings):
    if settings['host_kind'] == 'vanilla':
        return game
    provided = settings['host_path']
    if provided and provided!='@utt':
        return Path(provided).expanduser().resolve()
    if settings['host_kind'] == 'utt':
        return game.parents[1] / 'workshop' / 'content' / '394360' / UTT_WORKSHOP_ID
    raise ValueError('请在模型导入设置中选择宿主 Mod 根目录')


class PositionConflict(ValueError):
    def __init__(self, message, kind, candidates):
        super().__init__(message)
        self.kind = kind
        self.candidates = candidates


class EquipmentHost:
    def __init__(self, game_root, options):
        if not game_root or not (Path(game_root) / 'common/units').is_dir():
            raise ValueError('模型导入需要已安装的游戏根目录')
        self.options = options
        self.game = Path(game_root).resolve()
        self.root = _registered_host(self.game, options)
        self.profile_key = self.root.as_posix().casefold() if options['host_kind'] == 'custom' else options['host_kind']
        self.mappings = options.get('host_mappings', {}).get(self.profile_key, {})
        from hio4_asset_resources import local_workshop_dependencies

        declared, self.dependency_issues = local_workshop_dependencies(self.root, str(self.game), []) if self.root != self.game else ([], [])
        self.roots = list(dict.fromkeys((self.game, *declared, self.root)))
        self.files, self.parsed = {}, {}
        self.types, self.technologies, self.sprites = {}, {}, defaultdict(set)
        self.sprite_sources = defaultdict(lambda: defaultdict(list))
        self.texts = {}
        self.generated = set()
        self.name = ''
        for root in self.roots:
            descriptor = root / 'descriptor.mod'
            if root != self.game:
                if not descriptor.is_file() or not (root / 'common').is_dir():
                    raise ValueError(f'宿主 Mod 缺少 descriptor.mod 或 common：{root}')
                metadata = parse(descriptor.read_text('utf-8-sig'))
                name = scalar(metadata, 'name')
                if not name:
                    raise ValueError(f'宿主 Mod 缺少启动器名称：{descriptor}')
                if root == self.root:
                    self.name = name
                for mask in fields(metadata, 'replace_path'):
                    path = mask.replace('\\', '/').strip('/').lower()
                    self.files = {key: value for key, value in self.files.items()
                                  if key != path and not key.startswith(path + '/')}
            for folder in ('common/units', 'common/technologies', 'common/scripted_effects',
                           'common/on_actions', 'common/special_projects', 'events'):
                for file in sorted((root / folder).rglob('*.txt')):
                    rel = file.relative_to(root).as_posix()
                    if '/equipment/modules/' not in rel:
                        self.files[rel.lower()] = (root, file)

    def source(self, record, field, symbol):
        root, path, node = record[:3]
        return dict(field=field, symbol=symbol, relative=path.relative_to(root).as_posix(), line=node['line'],
                    layer='game' if root == self.game else 'host' if root == self.root else 'dependency')

    def effective_graphics(self, folder, extension, *, models=False):
        from hio4_source_graph import iter_source_files
        active = {}
        layers = list(self.roots)
        if (models and self.options['shield_game_models']) or (
                not models and self.options['shield_game_icons'] and folder.endswith('graphic_db')):
            from hio4_game_library import packages
            layers[1:1] = list(packages(self.game))
        for root in layers:
            descriptor = root / 'descriptor.mod'
            if descriptor.is_file():
                for mask in fields(parse(descriptor.read_text('utf-8-sig')), 'replace_path'):
                    mask = mask.replace(chr(92), '/').strip('/').lower()
                    active = {k:v for k,v in active.items() if k != mask and not k.startswith(mask+'/')}
            for path in iter_source_files(root / folder, root):
                if path.suffix.lower() == extension:
                    relative = path.relative_to(root).as_posix()
                    active[relative.lower()] = relative, path
        return active

    def shield_source(self, path, kind):
        if self.origin(path).is_relative_to(self.game):
            return self.options['shield_game_' + kind]
        return self.options['shield_host' if kind == 'models' else 'shield_icons']

    def origin(self, path):
        for base in (self.game/'dlc', self.game/'integrated_dlc'):
            if path.is_relative_to(base):
                return base/path.relative_to(base).parts[0]
        return next(root for root in reversed(self.roots) if path.is_relative_to(root))

    def read(self, path):
        if path not in self.parsed:
            raw = path.read_bytes()
            encoding = 'utf-8-sig' if raw.startswith(b'\xef\xbb\xbf') else 'utf-8'
            text = raw.decode(encoding)
            self.parsed[path] = text, encoding, parse(text, spans=True)
        return self.parsed[path]

    def text(self, path):
        if path not in self.texts:
            self.texts[path] = path.read_bytes().decode('utf-8-sig', errors='replace')
        return self.texts[path]

    def load(self, archetype):
        if archetype in self.types:
            return
        types, technologies = {}, {}
        duplicate = None
        pattern = re.compile(r'\b' + re.escape(archetype) + r'\b', re.I)
        for rel, (root, path) in self.files.items():
            if not rel.startswith('common/units/equipment/') or not pattern.search(self.text(path)):
                continue
            nodes = self.read(path)[2]
            for node in _entries(nodes, 'equipments'):
                if node['key'] == archetype or scalar(node['value'], 'archetype') == archetype:
                    if node['key'] in types:
                        raise ValueError(f'宿主装备定义重复：{node["key"]}')
                    types[node['key']] = (root, path, node)
            for node in _entries(nodes, 'duplicate_archetypes'):
                if node['key'] == archetype:
                    duplicate = (root, path, node)
        self.types[archetype] = types
        self.technologies[archetype] = technologies
        if duplicate:
            self._expand_duplicate(archetype, duplicate, types)
        if not types:
            return
        references = re.compile(r'\b(?:' + '|'.join(map(re.escape, sorted(types))) + r')\b')
        for rel, (root, path) in self.files.items():
            technology_file = rel.startswith('common/technologies/')
            unit_file = rel.startswith('common/units/') and not rel.startswith('common/units/equipment/')
            if not (technology_file or unit_file) or not references.search(self.text(path)):
                continue
            nodes = self.read(path)[2]
            if technology_file:
                for node in _entries(nodes, 'technologies'):
                    enabled = {item['value'] for group in blocks(node['value'], 'enable_equipments')
                               for item in group if isinstance(item['value'], str)}
                    if enabled & types.keys():
                        technologies[node['key']] = (root, path, node, enabled)
            else:
                for node in _entries(nodes, 'sub_units'):
                    sprite = scalar(node['value'], 'sprite')
                    for need in blocks(node['value'], 'need'):
                        if sprite and any(item['key'] in types and item['value'] not in ('0', '0.0') for item in need):
                            self.sprites[archetype].add(sprite)
                            self.sprite_sources[archetype][sprite].append(
                                self.source((root, path, node), 'need → sprite', sprite))

    def _expand_duplicate(self, archetype, duplicate, types):
        root, path, definition = duplicate
        base = scalar(definition['value'], 'archetype')
        if not base or base == archetype:
            return
        self.load(base)
        original = self.types[base]
        if base not in original:
            return
        types[archetype] = (root, path, {**parse(f'{archetype} = {{ is_archetype = yes }}')[0], 'line': definition['line']})
        for key, (_, _, node) in original.items():
            suffix = key.removeprefix(base)
            if not re.fullmatch(r'_\d+', suffix):
                continue
            copied = []
            for field in node['value']:
                if field['key'] == 'parent' and isinstance(field['value'], str):
                    parent = field['value']
                    copied.append('parent = ' + (archetype + parent[len(base):] if parent.startswith(base) else parent))
                elif field['key'] in ('year', 'visual_level', 'priority', 'module_slots', 'is_buildable'):
                    copied.append(field['code'])
            concrete = archetype + suffix
            raw = f'{concrete} = {{ archetype = {archetype} ' + ' '.join(copied) + ' }'
            types.setdefault(concrete, (root, path, {**parse(raw)[0], 'line': definition['line']}))
            self.generated.add(concrete)

    def family_for(self, key):
        if not KEY.fullmatch(key):
            return None
        family = re.sub(r'_\d+$', '', key)
        self.load(family)
        record = self.types[family].get(family)
        if record and scalar(record[2]['value'], 'is_archetype') == 'yes' and key in self.types[family]:
            return family
        explicit = set()
        for relative, (_, path) in self.files.items():
            if not relative.startswith('common/units/equipment/'):
                continue
            if key not in self.text(path):
                continue
            for node in _entries(self.read(path)[2], 'equipments'):
                if node['key'] == key and (target := scalar(node['value'], 'archetype')):
                    explicit.add(target)
        return next(iter(explicit)) if len(explicit) == 1 else None

    def tiers(self, archetype, parent=None):
        self.load(archetype)
        types = self.types[archetype]
        prefix = re.sub(r'_\d+$', '', parent) if parent in types else archetype
        numbered = {key for key in types if re.fullmatch(re.escape(prefix) + r'_\d+', key)}
        eligible = numbered or (types.keys() - {archetype})
        options = []
        for tech, (_, _, node, enabled) in self.technologies[archetype].items():
            year = _number(node['value'], 'start_year')
            for equipment in enabled & eligible:
                record = types[equipment][2]['value']
                if scalar(record, 'is_buildable') == 'no':
                    continue
                if year:
                    options.append((year, tech, equipment))
        return sorted(set(options))

    def numbered_tiers(self, archetype, parent=None):
        tiers = self.tiers(archetype, parent)
        if self.root != self.game and archetype == 'modern_tank_chassis':
            standard = {f'modern_tank_chassis_{index}': index for index in range(10)}
            if all(row[2] in standard for row in tiers):
                return [(standard[row[2]], row) for row in tiers]
        return list(enumerate(tiers, 1))

    def resolve(self, spec, service_year, requires_tech, tier_override=None):
        archetype, parent, fallback_sprite, role = spec
        tiers = self.tiers(archetype, parent)
        types = self.types[archetype]
        if parent not in types and not tiers:
            raise ValueError(f'宿主无具体装备定义：{archetype} / {parent}')
        from hio4_years import tier_floor
        year_to_use = tier_floor(service_year,(row[0] for row in tiers))
        if tiers and year_to_use is None:
            raise ValueError(f'{archetype} · {service_year} 早于首个科技档位，请核对服役起始年份')
        candidates = [row for row in tiers if row[0] == year_to_use]
        if len(candidates) > 1:
            key = str(year_to_use)
            preferred = (tier_override or {}).get(key)
            picked = [row for row in candidates if preferred == f'{row[1]}/{row[2]}']
            if not picked:
                raise PositionConflict(f'{archetype} 在 {key} 年有多个档位',
                    'host_tier_conflict', [
                        dict(id=f'{tech}/{equipment}', year=year, tech=tech, equipment=equipment,
                             evidence=self.source(self.technologies[archetype][tech], 'enable_equipments', equipment))
                        for year, tech, equipment in candidates])
            candidates = picked
        chosen = candidates[0] if candidates else None
        if requires_tech and not chosen:
            raise ValueError(f'宿主没有从科技启用 {archetype} 的可用档位')
        if chosen:
            year, tech, equipment = chosen
            parent = scalar(types[equipment][2]['value'], 'parent') or (parent if parent in types else equipment)
        else:
            year, tech, equipment = service_year, None, parent
        options = self.sprites[archetype]
        sprite = (fallback_sprite if fallback_sprite in options or len(options) != 1 else next(iter(options)))
        modern_sprites = {
            'modern_tank_chassis': 'modern_armor',
            'modern_tank_artillery_chassis': 'modern_sp_artillery_brigade',
            'modern_tank_aa_chassis': 'modern_sp_anti_air_brigade',
            'modern_tank_destroyer_chassis': 'medium_armor',
        }
        if archetype in modern_sprites:
            preferred = modern_sprites[archetype] if self.root != self.game else 'medium_armor'
            if preferred in options:
                sprite = preferred
        return dict(archetype=archetype, parent=parent, sprite=sprite, role=role,
                    year=year, tech=tech, equipment=equipment)

    def resolve_position(self, spec, service_year, requires_tech, selected=None):
        canonical, parent, sprite, role = spec
        override = self.mappings.get(canonical, {})
        target = override.get('archetype') or canonical
        explicit_sprite = override.get('sprite') or ''
        if not KEY.fullmatch(target) or (explicit_sprite and not KEY.fullmatch(explicit_sprite)):
            raise ValueError('宿主装备族或精灵标识符无效')
        self.load(target)
        types = self.types[target]
        family = types.get(target)
        if not family or scalar(family[2]['value'], 'is_archetype') != 'yes':
            raise ValueError(f'宿主未定义装备族 {target}，请检查装备定位映射')
        if parent not in types:
            roots = [key for key, (_, _, node) in types.items() if key != target and not scalar(node['value'], 'parent')]
            if len(roots) == 1:
                parent = roots[0]
        evidence = self.sprites[target] | {
            value for _, _, node in types.values() if (value := scalar(node['value'], 'sprite'))}
        if not sprite and len(evidence) == 1:
            sprite = next(iter(evidence))
        tiers=dict(override.get('tiers') or {})
        if selected and selected.get('equipment'):
            service_year=selected['year']
            tiers[str(service_year)]=selected['technology']+'/'+selected['equipment']
        result = self.resolve((target, parent, sprite, role), service_year, requires_tech, tiers)
        if selected and selected.get('equipment') and result['equipment']!=selected['equipment']:
            raise ValueError(f"{target} 指定的装备档位已失效，请重新选择")
        if explicit_sprite:
            if explicit_sprite not in evidence:
                raise ValueError(f'宿主未为 {target} 定义精灵 {explicit_sprite}')
            result['sprite'] = explicit_sprite
        elif evidence and result['sprite'] not in evidence:
            if len(evidence) == 1:
                result['sprite'] = next(iter(evidence))
            else:
                raise PositionConflict(f'宿主精灵有多个候选：{target}', 'host_sprite_conflict', [
                    dict(id=value, sprite=value, evidence=next(iter(self.sprite_sources[target][value]),
                         self.source(family, 'archetype', target))) for value in sorted(evidence)])
        if not result['sprite']:
            raise ValueError(f'无法识别 {target} 的宿主精灵')
        return {**result, 'canonical_archetype': canonical}

    def trace(self, position):
        archetype = position['archetype']
        records = self.types[archetype]
        equipment = position['equipment']
        chain = [self.source(records[archetype], 'archetype', archetype)]
        seen = {archetype}
        while equipment and equipment not in seen and equipment in records:
            seen.add(equipment)
            record = records[equipment]
            chain.append(self.source(record, 'equipment' if len(chain) == 1 else 'parent', equipment))
            equipment = scalar(record[2]['value'], 'parent')
        chain.extend(self.sprite_sources[archetype][position['sprite']][:4])
        tech = position['tech']
        if tech:
            record = self.technologies[archetype][tech]
            chain.append(self.source(record, 'enable_equipments', tech))
            if not fields(record[2]['value'], 'folder'):
                chain.extend(self.tech_grants(tech))
        return chain

    def tech_grants(self, tech):
        results = []
        for rel, (root, path) in self.files.items():
            if not rel.startswith(('events/', 'common/scripted_effects/', 'common/on_actions/', 'common/special_projects/')):
                continue
            text = path.read_text('utf-8-sig', errors='replace')
            if tech not in text or 'set_technology' not in text:
                continue
            try:
                nodes = self.read(path)[2]
            except (ValueError, UnicodeError):
                continue
            for node in walk(nodes):
                if node['key'] == 'set_technology' and isinstance(node['value'], list) and fields(node['value'], tech):
                    results.append(self.source((root, path, node), 'set_technology', tech))
                    if len(results) == 8:
                        return results
        return results

    def model_binding(self, archetype, parent=None, sprite=None):
        self.load(archetype)
        candidates = self.types[archetype]
        if archetype not in candidates or scalar(candidates[archetype][2]['value'], 'is_archetype') != 'yes':
            return None
        concrete = {key: row for key, row in candidates.items() if key != archetype}
        parents = [key for key, row in concrete.items() if not scalar(row[2]['value'], 'parent')]
        sprite_names = sorted(self.sprites[archetype] | {
            value for _, _, node in candidates.values() if (value := scalar(node['value'], 'sprite'))})
        numbered_roots = [key for key in parents if re.fullmatch(re.escape(archetype) + r'_\d+', key)]
        choices = numbered_roots or parents
        parent = parent or (choices[0] if len(choices) == 1 else None)
        sprite = sprite or (sprite_names[0] if len(sprite_names) == 1 else None)
        report = dict(archetype=archetype, equipment_types=sorted(candidates), parent_candidates=sorted(concrete),
                      sprite_candidates=sprite_names, dependencies=[self.name] if self.name else [],
                      definition_source=str(candidates[archetype][1]))
        if parent not in concrete or sprite not in sprite_names:
            return dict(report, issue='请选择宿主中已定义的具体父型号和精灵')
        return dict(report, parent=parent, sprite=sprite, modules={}, module_slots=True)


def host_preview(project, options, route, service_year, *, review=False):
    from hio4_source_build import binding_spec, project_binding

    canonical = route.get('archetype') or 'modern_tank_chassis'
    if (options or {}).get('host_kind')=='utt' and not review:
        import json
        catalog=json.loads((Path(__file__).resolve().parents[1]/'shared/utt_positions.json').read_text('utf8'))
        row=catalog.get(canonical)
        if row and row['tiers']:
            if type(service_year) is not int or not 1800<=service_year<=2200:raise ValueError('请输入 1800–2200 的服役年份')
            tiers=[dict(year=t['year'],tech=t['technology'],equipment=t['equipment']) for t in row['tiers']]
            from hio4_years import tier_floor
            floor=tier_floor(service_year,(x['year'] for x in tiers))
            best=next((x for x in tiers if x['year']==floor),None)
            result=dict(profile_key='utt',name='UTT 3.0',root=options.get('host_path') or '@utt',
                        canonical=canonical,tiers=tiers,dependency_issues=[],evidence=[],builtin=True)
            if best:result['position']=dict(**best,archetype=row['family'],parent=next(t['base'] for t in row['tiers'] if t['equipment']==best['equipment']),sprite=row['sprite'])
            else:result['issue']='无对应的 UTT 科技 '+canonical
            return result
    host = EquipmentHost(project.get('game_root'), import_settings(options))
    try:
        spec = binding_spec(project_binding({**route, 'archetype': canonical,
                                             'route_uid': route.get('route_uid', '')}))
    except ValueError:
        spec = (canonical, route.get('parent') or '', route.get('sprite') or '', route.get('code') or '')
    if type(service_year) is not int or not 1800 <= service_year <= 2200:
        raise ValueError('请输入 1800–2200 的服役年份')
    result = dict(profile_key=host.profile_key, name=host.name, root=str(host.root), canonical=canonical,
                  dependency_issues=host.dependency_issues)
    try:
        resolved = host.resolve_position(spec, service_year, requires_tech=False)
    except PositionConflict as error:
        result.update(issue=str(error), tiers=[], conflict=dict(kind=error.kind, candidates=error.candidates,
                                                               service_year=service_year, archetype=canonical))
    except ValueError as error:
        result.update(issue=str(error), tiers=[])
    else:
        result.update(position=resolved, evidence=host.trace(resolved),
                      tiers=[dict(year=y, tech=t, equipment=e)
                             for y, t, e in host.tiers(resolved['archetype'], resolved['equipment'])])
    if review:
        from hio4_skill_review import review_host
        result['skill'] = review_host(host, result.get('position', {}).get('archetype') or canonical)
    return result


def _flagged(text):
    return str(text).replace('\\', '\\\\').replace('"', '\\"').replace('\r', ' ').replace('\n', ' ')


def _write_localisation(write, key, values):
    for lang, entries in values.items():
        write(f'localisation/replace/{key}_l_{lang}.yml',
              f'l_{lang}:\n' + ''.join(f' {name}:0 "{_flagged(value)}"\n' for name, value in entries.items()),
              bom=True)


class ImportPlan:
    def __init__(self, game, options, namespace):
        self.options = options
        self.host = EquipmentHost(game, options)
        self.namespace = namespace
        self.schedule = {}
        self.shield_targets = []
        self.rows, self.aliases, self.primary = [], {}, {}
        self.year_groups = defaultdict(list)
        self.primary_suffix = {}
        self.overlays = defaultdict(dict)
        self.shielded = []

    @property
    def pool(self):
        return self.options['method'] == 'chassis_pool'

    @property
    def extras_in_pool(self):
        return self.options['method'] in ('hybrid', 'chassis_pool')

    @property
    def event(self):
        return not self.extras_in_pool and self.options['trigger'] == 'event'

    @property
    def startup(self):
        return self.event and self.options['event_timing'] == 'startup'

    def prepare_tiers(self, grouped, families):
        from hio4_source_build import binding_spec,model_bindings
        from hio4_tier_plan import assign
        requests={}
        cache={}
        for tag,models in grouped.items():
            for model in models:
                family=families[model['family_uid']]
                year=model.get('first_service_year') or family['first_service_year']
                for binding in model_bindings(model):
                    role,parent,_,_=binding_spec(binding)
                    target=self.host.mappings.get(role,{}).get('archetype') or role
                    if (target,parent) not in cache:
                        cache[target,parent]=[dict(year=y,technology=t,equipment=e)
                                              for y,t,e in self.host.tiers(target,parent)]
                    requests[model['model_uid'],tag,role]=(model,year,cache[target,parent])
        self.schedule=assign(requests,self.options['host_kind'])

    def register(self, stem, model, family, source_country, tag, bindings, visual_level):
        year = model.get('first_service_year') or family['first_service_year']
        aliases = []
        for spec in bindings:
            selection=self.schedule.get((model['model_uid'],tag,spec[0]))
            host = self.host.resolve_position(spec, year, requires_tech=not self.startup,selected=selection)
            suffix = f'_{host["role"]}' if len(bindings) > 1 else ''
            kind = stem + suffix + (f'_{tag}' if tag != 'GEN' else '_GEN')
            row = dict(host, model_uid=model['model_uid'],tier_mode=(selection or {}).get('mode'),stem=stem, kind=kind, model=model, source_country=source_country, tag=tag,
                       service_year=year, primary=bool(model.get('preferred_default')) and not self.event and spec==bindings[0])
            row['registration'] = ('shield_only' if not self.options['add_models'] else
                                   'pool' if self.pool or (self.extras_in_pool and not row['primary']) else
                                   'native_default' if row['primary'] else 'event' if self.event else 'technology')
            self.rows.append(row)
            if not self.options['add_models']:
                continue
            if row['primary']:
                key = (tag, row['equipment'])
                if key in self.primary:
                    raise ValueError('同一国家同一底盘只能指定一个默认模型：' + row['equipment'])
                self.primary[key] = row
                if not self.pool:
                    if row['equipment'] in self.host.generated:
                        raise ValueError('宿主动态派生的底盘请通过具体底盘池指定默认模型：' + row['equipment'])
                    tiers = {tier[2]: index for index, tier in self.host.numbered_tiers(row['archetype'], row['equipment'])}
                    # Keep the existing one-based IDs for short series and UTT _0.._9.
                    if len(tiers) >= 10 and min(tiers.values()) == 1:
                        tiers = {key: index - 1 for key, index in tiers.items()}
                    if tiers and max(tiers.values()) >= limits.PRIMARY_COUNT:
                        raise ValueError(f'默认外观档位超出 {limits.PRIMARY_COUNT} 个预留等级：' + row['archetype'])
                    level = limits.PRIMARY_BASE + tiers[row['equipment']]
                    if not self.extras_in_pool:
                        key = tag, host['sprite'], host['year'], family['family_uid']
                        self.primary_suffix[key] = visual_level % limits.FAMILY_SIZE
            elif self.extras_in_pool:
                continue
            elif self.event:
                if not limits.EVENT_MIN <= visual_level <= limits.EVENT_MAX:
                    raise ValueError(f'事件模型编号必须在 {limits.EVENT_MIN}–{limits.EVENT_MAX}：' + stem)
                level = limits.EVENT_OFFSET + visual_level
            else:
                # Default choices may be visited after their derivatives.
                self.year_groups[tag, host['sprite'], host['year']].append(
                    (row, family['family_uid'], visual_level, aliases))
                continue
            if not self.pool:
                self._alias(row, level, aliases)
        return aliases

    def _alias(self, row, level, aliases):
        row['level'] = level
        scope = '' if row['tag'] == 'GEN' else row['tag'] + '_'
        alias = f'{scope}{row["sprite"]}_{level}_entity'
        if self.aliases.setdefault(alias, row['stem']) != row['stem']:
            raise ValueError('视觉等级与同一国家、精灵的模型冲突：' + alias)
        if alias not in aliases:
            aliases.append(alias)

    def assign_priorities(self):
        self._assign_year_levels()
        groups = defaultdict(list)
        for row in self.rows:
            if row['registration'] == 'pool':
                groups[row['tag'], row['equipment']].append(row)
        for group in groups.values():
            ranks = {}
            for row in sorted(group, key=lambda r: not r['primary']):
                rank = ranks.setdefault(row['stem'],len(ranks))
                row['pool_weight'] = limits.POOL_FIRST - rank * limits.POOL_STEP

    def _assign_year_levels(self):
        for (tag, sprite, year), entries in self.year_groups.items():
            prefix = (year % 100) * limits.YEAR_SIZE
            groups = defaultdict(list)
            for row, uid, number, aliases in entries:
                groups[uid].append((row, number, aliases))
            ordered = sorted(groups, key=lambda uid: (min(i[1] for i in groups[uid]), uid))
            free = iter(range(limits.FAMILY_SIZE, limits.YEAR_SIZE, limits.FAMILY_SIZE))
            for uid in ordered:
                chosen = self.primary_suffix.get((tag, sprite, year, uid))
                offset = 0 if chosen is not None else next(free, None)
                if offset is None:
                    raise ValueError(f'{tag}/{sprite}/{year} 普通型号族超过 9 个，不能借用相邻年份')
                for row, number, aliases in groups[uid]:
                    suffix = number % limits.FAMILY_SIZE
                    # When a derivative is primary, its base takes the vacated slot.
                    if chosen is not None and suffix == 0:
                        suffix = chosen
                    self._alias(row, prefix + offset + suffix, aliases)

    def _edit(self, path, node, value, *, whole=False):
        span = (node['start'] if whole else node['value_start'], node['end'])
        if span in self.overlays[path] and self.overlays[path][span] != value:
            raise ValueError(f'同一宿主字段收到不同修改：{path}:{node["line"]}')
        self.overlays[path][span] = value

    def _insert(self, path, node, script):
        self.overlays[path][node['end'] - 1, node['end'] - 1] = script

    def _shield(self):
        # Shield-only targets never participate in registration, priority or localisation.
        if self.options.get('joint_medium_mask'):
            for family in ('medium_tank_chassis', 'modern_tank_chassis'):
                tiers = self.host.tiers(family)
                if not tiers:
                    raise ValueError('找不到联合屏蔽所需的底盘科技 ' + family)
                for year, tech, equipment in tiers:
                    self.shield_targets.append(dict(tag=self.options['joint_medium_tag'], archetype=family,
                                                    equipment=equipment, sprite='medium_armor', year=year, tech=tech))
        targets = self.rows + self.shield_targets
        scopes = {(row['tag'], row['archetype']) for row in targets}
        concrete = {(tag, key) for tag, family in scopes if tag != 'GEN' or self.options['shield_shared']
                    for key in self.host.types[family]}
        # Shared fallback pools are scoped to the actual tiers being rebuilt.
        if self.options['shield_shared']:
            concrete.update(('GEN', row[key]) for row in targets for key in ('equipment','archetype'))
        used = {row['model'].get('source_recipe',{}).get('entity') for row in self.rows}
        folder = 'gfx/interface/equipmentdesigner/graphic_db'
        pool_files = self.host.effective_graphics(folder,'.txt',models=True)
        for relative, path in pool_files.values():
            if not self.host.shield_source(path, 'models'):
                continue
            root = self.host.origin(path)
            raw = path.read_text('utf-8-sig')
            if not any(key in raw for _, key in concrete):
                continue
            for country in self.host.read(path)[2]:
                if not isinstance(country['value'], list):
                    continue
                tag = 'GEN' if country['key'] == 'default' else country['key']
                for chassis in country['value']:
                    if (tag, chassis['key']) not in concrete or not isinstance(chassis['value'], list):
                        continue
                    for pool in chassis['value']:
                        body = pool['value']
                        if pool['key'] != 'pool' or not isinstance(body, list):
                            continue
                        if not any(n['key'] in ('model','models') and n['value'] for n in body):
                            continue
                        mixed = any(n['key'] in ('icons','icon') and n['value'] for n in body)
                        remove = [n for n in body if n['key'] in ('models','model','models_weight')] if mixed else [pool]
                        for node in remove:
                            self._edit(path, node, '', whole=True)
                        self.shielded.append((relative, chassis['key'], pool['line'], str(root), tag))
        native = set()
        for row in targets:
            tag, sprite, archetype = (row[field] for field in ('tag', 'sprite', 'archetype'))
            if tag == 'GEN':
                continue
            if sprite == 'medium_armor':
                # Never rename a shared fallback for a single family.
                if not (self.options.get('joint_medium_mask') and tag == self.options['joint_medium_tag']
                        and self.host.root == self.host.game and all((tag,a) in scopes for a in ('medium_tank_chassis','modern_tank_chassis'))):
                    continue
                native.update((f'{tag}_medium_armor_entity', f'{tag}_modern_armor_entity'))
                if self.options['shield_shared']:
                    native.add('medium_armor_entity')
            for key, (_, _, node) in self.host.types[archetype].items():
                level = scalar(node['value'], 'visual_level')
                if key != archetype and level and level.isdecimal():
                    native.add(f'{tag}_{sprite}_{level}_entity')
        if not native:
            return
        aliases = re.compile(r'\b(?:' + '|'.join(map(re.escape, sorted(native))) + r')\b')
        renamed = {}
        for relative, path in self.host.effective_graphics('gfx/entities','.asset',models=True).values():
            if not self.host.shield_source(path,'models'):
                continue
            root = self.host.origin(path)
            raw = path.read_text('utf-8-sig', errors='replace')
            if not aliases.search(raw):
                continue
            for node in walk(self.host.read(path)[2]):
                if node['key'] != 'entity' or not isinstance(node['value'], list):
                    continue
                name = scalar(node['value'], 'name') or ''
                if name not in native:
                    continue
                field = next(field for field in node['value'] if field['key'] == 'name')
                hidden = f'{self.namespace}_masked_{name}'
                self._edit(path, field, f'"{hidden}"')
                if name in used:
                    self.masked_references[name] = hidden
                self.shielded.append((relative, name, node['line'], str(root), 'GEN' if name == 'medium_armor_entity' else name.split('_')[0]))
                renamed[name] = hidden
        if self.options.get('joint_medium_mask') and renamed:
            # Preserve explicit references of unrelated countries and roles.
            for relative, path in pool_files.values():
                if not aliases.search(self.host.text(path)):
                    continue
                for node in walk(self.host.read(path)[2]):
                    if node['key'] not in ('model', 'models'):
                        continue
                    for item in (node['value'] if isinstance(node['value'],list) else [node]):
                        if not isinstance(item['value'], str) or item['value'] not in renamed:
                            continue
                        if any(a <= item['start'] < b for a,b in self.overlays[path]):
                            continue
                        self._edit(path,item,renamed[item['value']])

    def _aux(self, row):
        kind = row['kind']
        source = self.host.types[row['archetype']]
        inherited = (source.get(row['parent'], source[row['equipment']])[2]['value'],
                     source[row['archetype']][2]['value'])
        slots = ' module_slots = inherit' if any(fields(body, 'module_slots') for body in inherited) else ''
        priority = scalar(source[row['equipment']][2]['value'], 'priority')
        priority = priority if priority and priority.lstrip('-').isdecimal() else '-1'
        return (f'{kind}_equipment = {{ archetype = {row["archetype"]} parent = {row["parent"]}{slots}'
                f' year = {row["service_year"]} visual_level = {row["level"]} priority = {priority}'
                f' variant_name = {kind}_variant_name derived_variant_name = {kind}_variant_name'
                ' is_buildable = no }')

    def _primary(self, names):
        grouped = defaultdict(list)
        for (_, chassis), row in self.primary.items():
            grouped[chassis].append(row)
        for chassis, rows in grouped.items():
            row = rows[0]
            _, path, node = self.host.types[row['archetype']][chassis]
            name = f'{self.namespace}_{chassis}_default'
            for entry in rows:
                entry['derived_variant_name'] = name
            old = scalar(node['value'], 'derived_variant_name') or chassis
            inserted = []
            for key, value in (('visual_level', str(row['level'])), ('derived_variant_name', name)):
                field = next((field for field in node['value'] if field['key'] == key), None)
                if field:
                    self._edit(path, field, value)
                else:
                    inserted.append(f'\n\t\t{key} = {value}')
            if inserted:
                self._insert(path, node, ''.join(inserted) + '\n\t')
            old_level = _number(node['value'], 'visual_level')
            sprite = row['sprite']
            overridden = {entry['tag'] for entry in rows}
            for lang, entries in names.items():
                entries[name] = f'${old}$' if old != name else chassis
                for entry in rows:
                    tag = entry['tag']
                    entries[name if tag == 'GEN' else f'{tag}_{name}'] = self._display(entry, lang)
            # The chassis field is shared. Carry existing generic and national appearances forward.
            fallback = f'{sprite}_{row["level"]}_entity'
            old_generic = f'{sprite}_{old_level}_entity'
            observed = set()
            pattern = re.compile(r'\b(?:[A-Z0-9]{3}_)?' + re.escape(old_generic) + r'\b')
            for root in dict.fromkeys((self.host.game, self.host.root)):
                for asset in (root / 'gfx/entities').rglob('*.asset'):
                    observed.update(pattern.findall(asset.read_text('utf-8-sig', errors='replace')))
            for entity in sorted(observed):
                tag = 'GEN' if entity == old_generic else entity.split('_', 1)[0]
                if tag in overridden or ((self.options['shield_host'] or self.options['shield_game_models']) and (tag, row['archetype'])
                                         in {(r['tag'], r['archetype']) for r in self.rows}):
                    continue
                alias = fallback if tag == 'GEN' else f'{tag}_{fallback}'
                if alias not in self.aliases:
                    self.fallbacks[alias] = entity

    def _display(self, row, lang):
        return localized_name(row['model'], row['source_country'], 'en' if lang == 'english' else 'zh',
                              year=row['service_year'], options=self.options)

    def _debug(self, entries, rows):
        if not self.options['debug_names']:
            return
        for family in sorted({row['archetype'] for row in self.rows}):
            for index, (year, tech, chassis) in self.host.numbered_tiers(family):
                entries[tech] = f'test{100 + index} [{year}] {tech}'
                entries[chassis] = f'test{200 + index} [{year}] {chassis}'
                _, _, node = self.host.types[family][chassis]
                derived = scalar(node['value'], 'derived_variant_name')
                if derived:
                    entries[derived] = f'test{300 + index} [{year}] {derived}'
                for row in rows:
                    if row['equipment'] == chassis and row['primary'] and not self.pool:
                        key = f'{self.namespace}_{chassis}_default'
                        entries[key] = f'test{300 + index} [{year}] {key}'
                        entries[f'{row["tag"]}_{key}' if row['tag'] != 'GEN' else key] = (
                            f'test{500 + index} {row["model"].get("name_en", row["stem"])}')
            entries[family] = 'test1 ' + family
            entries['tank_designer_' + family] = 'test4 ' + family
        if 'modern_tank_chassis' in self.host.types:
            for key, index in (('main_battle_tank_chassis', 2), ('modern_armor', 3), ('modern_tank_equipment', 5),
                               ('modern_tank_equipment_1', 401), ('modern_tank_equipment_1_short', 402),
                               ('USA_modern_tank_equipment_1', 411), ('USA_modern_tank_equipment_1_short', 412)):
                entries.setdefault(key, f'test{index} {key}')

    def emit(self, write, patch):
        self.assign_priorities()
        self.masked_references, self.fallbacks = {}, {}
        if self.options['shield_host'] or self.options['shield_game_models']:
            self._shield()
        rows = self.rows if self.options['add_models'] else []
        names = {lang: {} for lang in LANGUAGES}
        if self.options['method'] == 'hybrid':
            missing = sorted({(r['tag'], r['equipment']) for r in rows} - self.primary.keys())
            if missing:
                raise ValueError('A 模式每个国家和底盘须指定一个默认模型：' +
                                 '、'.join('/'.join(pair) for pair in missing))
        if not self.pool:
            self._primary(names)
        for entries in names.values():
            self._debug(entries, rows)
        groups, pools, equipments = defaultdict(list), defaultdict(list), []
        for index, row in enumerate((r for r in rows if not r['primary']), 1):
            kind = row['kind']
            if self.extras_in_pool:
                pools[row['tag'], row['equipment']].append(row)
            else:
                groups[row['tag'], row['tech'] if not self.startup else None].append(kind + '_equipment')
                equipments.append(self._aux(row))
            for lang, entries in names.items():
                display = self._display(row, lang)
                entries[row['stem'] + '_entity'] = display
                if not self.extras_in_pool:
                    entries[kind + '_equipment'] = f'test{590 + index} {display}' if self.options['debug_names'] else display
                    entries[kind + '_variant_name'] = f'test{516 + index} {display}' if self.options['debug_names'] else display
                    if row['tag'] != 'GEN':
                        entries[row['tag'] + '_' + kind + '_variant_name'] = entries[kind + '_variant_name']
        if self.pool:
            for row in rows:
                if row['primary']:
                    pools[row['tag'], row['equipment']].insert(0, row)
                    for lang, entries in names.items():
                        entries[row['stem'] + '_entity'] = self._display(row, lang)
        if equipments:
            write(f'common/units/equipment/zz_{self.namespace}.txt', 'equipments = {\n' + '\n'.join(equipments) + '\n}\n')
            self._write_unlocks(groups, write)
        # A primary-only export may still change the shared chassis definition.
        for lang, entries in names.items():
            if entries:
                _write_localisation(write, self.namespace, {lang: entries})
        if pools:
            country_blocks = defaultdict(list)
            for (tag, chassis), candidates in pools.items():
                unique = {row['stem']:row['pool_weight'] for row in candidates}
                lines = [f'pool = {{ weight = {weight} models = {{ {stem}_entity }} }}'
                         for stem, weight in unique.items()]
                country_blocks['default' if tag == 'GEN' else tag].append(f'{chassis} = {{ ' + ' '.join(lines) + ' }')
            write(f'gfx/interface/equipmentdesigner/graphic_db/{self.namespace}_models.txt',
                  '\n'.join(f'{tag} = {{ ' + ' '.join(lines) + ' }' for tag, lines in country_blocks.items()) + '\n')
        if self.fallbacks:
            write(f'gfx/entities/zz_{self.namespace}_defaults.asset', ''.join(
                f'entity = {{ name = "{alias}" clone = "{entity}" }}\n' for alias, entity in self.fallbacks.items()))
        for path, edits in self.overlays.items():
            original, encoding, _ = self.host.read(path)
            updated = span_edit(original, edits)
            parse(updated)
            relative = path.relative_to(self.host.origin(path))
            patch(relative.as_posix(), updated.encode(encoding))

    def _write_unlocks(self, groups, write):
        hidden, events, startup = [], [], []
        completions = defaultdict(list)
        for index, ((tag, tech), keys) in enumerate(sorted(groups.items()), 1):
            key = f'{self.namespace}_models_{index}'
            hidden.append(f'{key} = {{ allow = {{ always = no }} research_cost = 1 '
                          'ai_will_do = { factor = 0 } enable_equipments = { ' + ' '.join(keys) + ' } }')
            action = f'set_technology = {{ {key} = 1 popup = no }}'
            condition = f'original_tag = {tag} ' if tag != 'GEN' else ''
            if self.event:
                event_id = f'{self.namespace}.{index}'
                limit = f'{condition}NOT = {{ has_tech = {key} }}'
                if tech:
                    limit += f' has_tech = {tech}'
                events.append(f'country_event = {{ id = {event_id} hidden = yes is_triggered_only = yes '
                              f'immediate = {{ if = {{ limit = {{ {limit} }} {action} }} }} }}')
                action = f'country_event = {{ id = {event_id} }}'
            if tech:
                completions[tech].append(f'if = {{ limit = {{ {condition}NOT = {{ has_tech = {key} }} }} {action} }}')
            else:
                startup.append(f'every_country = {{ limit = {{ {condition}NOT = {{ has_tech = {key} }} }} {action} }}')
        write(f'common/technologies/zz_{self.namespace}_models.txt', 'technologies = {\n' + '\n'.join(hidden) + '\n}\n')
        if events:
            write(f'events/{self.namespace}.txt', f'add_namespace = {self.namespace}\n' + '\n'.join(events) + '\n')
        if startup:
            write(f'common/on_actions/{self.namespace}.txt',
                  'on_actions = { on_startup = { effect = { ' + ' '.join(startup) + ' } } }\n')
        for tech, effects in completions.items():
            _, path, node, _ = next(tiers[tech] for tiers in self.host.technologies.values() if tech in tiers)
            trigger = next((child for child in node['value'] if child['key'] == 'on_research_complete'), None)
            payload = '\n\t\t\thidden_effect = { ' + ' '.join(effects) + ' }\n\t\t'
            if trigger:
                self._insert(path, trigger, payload)
            else:
                self._insert(path, node, '\n\t\ton_research_complete = {' + payload + '}\n\t')
