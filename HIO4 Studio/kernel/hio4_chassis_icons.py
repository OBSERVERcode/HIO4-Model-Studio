"""Bind imported two-dimensional icons to concrete host equipment."""
import json
import re

from hio4_model_import import EquipmentHost, import_settings
from hio4_named_routes import KEY
from hio4_source_cutoff import span_edit
from hio4_source_graph import iter_source_files
from hio4_source_scan import fields, parse, scalar, walk


def icon_modes(record):
    pool = record.get('add_to_pool', True)
    default = record.get('default_for_chassis', False)
    if type(pool) is not bool or type(default) is not bool:
        raise ValueError('图标绑定选项必须为开关')
    return pool, default


class ChassisIcons:
    def __init__(self, project, effective_derived=None):
        self.host = EquipmentHost(project.get('game_root'), import_settings(project.get('model_import')))
        self.effective_derived = effective_derived or {}
        self.targets = {}
        self.defaults = {}

    def resolve(self, key, year):
        if not KEY.fullmatch(key):
            raise ValueError('图标需要有效的宿主装备键')
        if (key, year) in self.targets:
            return self.targets[key, year]
        family = self.host.family_for(key) or key
        mapping = self.host.mappings.get(family, {})
        actual = mapping.get('archetype') or family
        if not KEY.fullmatch(actual):
            raise ValueError('宿主图标装备族标识符无效')
        self.host.load(actual)
        records = self.host.types[actual]
        if key != family and key in records:
            equipment = key
            matched = [tier for tier in self.host.tiers(actual, key) if tier[2] == key]
            tier_year = min((tier[0] for tier in matched), default=year)
        else:
            result = self.host.resolve((actual, '', '', ''), year, True, mapping.get('tiers'))
            equipment, tier_year = result['equipment'], result['year']
        techs = {tech for _, tech, key_id in self.host.tiers(actual, equipment) if key_id == equipment}
        derived = self.effective_derived.get(equipment) or scalar(records[equipment][2]['value'], 'derived_variant_name')
        # A derived localisation key shared by several chassis cannot identify one individual default.
        if derived and sum(scalar(row[2]['value'], 'derived_variant_name') == derived for row in records.values()) > 1:
            derived = None
        target = dict(equipment=equipment, archetype=actual, tier_year=tier_year, derived=derived, tech=next(iter(techs)) if len(techs)==1 else None)
        self.targets[key, year] = target
        return target

    def set_default(self, tag, target, texture, production=True, derived_alias=True, technology=False):
        country = '' if tag in ('GEN', 'default') else tag + '_'
        names = [f'GFX_{country}{target["equipment"]}_medium']
        if not production:
            names.clear()
        if technology:
            if not target['tech']:
                raise ValueError('无法确定唯一科技图标键：'+target['equipment'])
            names.append(f'GFX_{country}{target["tech"]}_medium')
        if derived_alias and not target['derived'] and not production:
            raise ValueError('目标底盘缺少唯一派生图标键：'+target['equipment'])
        if derived_alias and target['derived'] and KEY.fullmatch(target['derived']):
            derived = f'GFX_{country}{target["derived"]}_medium'
            if derived not in names:
                names.append(derived)
        for name in names:
            if self.defaults.setdefault(name, texture) != texture:
                raise ValueError(f'同一底盘只能指定一个默认图标：{tag} / {target["equipment"]}')
        return names

    def effective_files(self, stage, folder, extension):
        # Shield only host records. Compose with model edits already staged at the same path.
        active = self.host.effective_graphics(folder, extension)
        for path in iter_source_files(stage / folder, stage):
            if path.suffix.lower() == extension:
                relative = path.relative_to(stage).as_posix()
                if extension == '.txt' and relative.lower() not in active:
                    continue
                active[relative.lower()] = (relative, path)
        return active.values()

    def shield(self, stage, records, write, populated=()):
        options = self.host.options
        scope = options['designer_scope']
        whole_modern = scope == 'modern'
        empty = set()
        targets = set()
        for row in records:
            tags = {'default' if row['game_tag']=='GEN' else row['game_tag']}
            if self.host.options['shield_shared']:
                tags.add('default')
            else:
                tags.discard('default')
            targets.update((tag,key) for tag in tags for key in (row['equipment'],row['archetype']))
        changes = []
        folder = 'gfx/interface/equipmentdesigner/graphic_db'
        for relative, original in self.host.effective_graphics(folder,'.txt').values():
            if not self.host.shield_source(original, 'icons'):
                continue
            path = stage / relative if (stage / relative).is_file() else original
            raw = path.read_bytes()
            if scope == 'selected' and not any(key.encode() in raw for _, key in targets):
                continue
            encoding = 'utf-8-sig' if raw.startswith(bytes.fromhex('efbbbf')) else 'utf-8'
            text = raw.decode(encoding)
            edits = {}
            for country in parse(text, spans=True):
                if not isinstance(country['value'], list):
                    continue
                for chassis in country['value']:
                    pair = (country['key'], chassis['key'])
                    if not isinstance(chassis['value'], list) or not all(isinstance(v,str) for v in pair):
                        continue
                    if pair[0] == 'default' and not options['shield_shared']:
                        continue
                    if scope == 'selected' and pair not in targets:
                        continue
                    if whole_modern and not re.fullmatch(r'modern_tank_chassis(?:_\d+)?',pair[1]):
                        continue
                    for pool in chassis['value']:
                        body = pool['value']
                        if pool['key'] != 'pool' or not isinstance(body, list):
                            continue
                        if not any(n['key'] in ('icons','icon') and n['value'] for n in body):
                            continue
                        if scope != 'selected':
                            empty.add(pair)
                        mixed = any(n['key'] in ('models','model') and n['value'] for n in body)
                        remove = [n for n in body if n['key'] in ('icons','icon','icons_weight')] if mixed else [pool]
                        for node in remove:
                            edits[node['start'],node['end']] = ''
                        changes.append(dict(path=relative, source=str(self.host.origin(original)), line=pool['line'], tag=pair[0],
                                            equipment=pair[1], kept_models=mixed))
            if edits:
                updated = span_edit(text, edits)
                parse(updated)
                write(relative, updated.encode(encoding))
        if options['blank_designer'] and scope == 'selected':
            matched = {(r['tag'],r['equipment']) for r in changes}
            for row in records:
                tag = 'default' if row['game_tag']=='GEN' else row['game_tag']
                for candidate in {tag,'default'}:
                    if any((candidate,row[key]) in matched for key in ('equipment','archetype')):
                        empty.add((candidate,row['equipment']))
            empty = {(tag,key) for tag,key in empty if tag=='default' or ('default',key) not in empty}
        if options['blank_designer'] and options['shield_shared'] and whole_modern and changes:
            # One shared registration per concrete tier as in the verified UTT patch.
            empty = {('default', key) for _,_,key in self.host.tiers('modern_tank_chassis')}
            if not empty:
                raise ValueError('未能定位现代坦克的具体科技档')
        if options['blank_designer'] and changes:
            blank = 'gfx/interface/absolute_nothing.dds'
            if not (self.host.game/blank).is_file():
                raise ValueError('缺少游戏透明占位图 ' + blank)
            # Do not keep a shared blank for a tier being populated by this build.
            real_keys = {key for _,key in populated}
            entries = sorted((tag,key) for tag,key in empty if (tag,key) not in populated
                             and ('default',key) not in populated and not (tag=='default' and key in real_keys))
            if any(not KEY.fullmatch(k) for pair in entries for k in pair):
                raise ValueError('图标池含无效国家或装备键')
            lines = [f'{tag} = {{ {key} = {{ pool = {{ weight = 100 icons_weight = 1 icons = {{ {blank} }} }} }} }}'
                     for tag,key in entries]
            if lines:
                write(folder + '/hio4_designer_fallback.txt', ('\n'.join(lines)+'\n').encode())
            write('mapping/designer_fallback.json', json.dumps(dict(scope=scope,targets=entries,
                  populated=sorted(populated),texture=blank),indent=2).encode())
        write('mapping/icon_shield.json', json.dumps(changes, ensure_ascii=False, indent=2).encode())

    def emit_defaults(self, stage, prefix, write):
        if not self.defaults:
            return
        emit_sprite_defaults(self.defaults, self.effective_files(stage,'interface','.gfx'), prefix, write)


def emit_sprite_defaults(defaults, files, prefix, write):
    """Update existing sprites in place in the output overlay, defining only absent keys."""
    if not defaults:
        return
    touched = set()
    pattern = re.compile(r'\b(?:' + '|'.join(map(re.escape, sorted(defaults))) + r')\b')
    for relative, path in files:
        raw = path.read_bytes()
        encoding = 'utf-8-sig' if raw.startswith(b'\xef\xbb\xbf') else 'utf-8'
        if not pattern.search(raw.decode(encoding, errors='replace')):
            continue
        text = raw.decode(encoding)
        edits = {}
        for node in walk(parse(text, spans=True)):
            if (node['key'] or '').lower() != 'spritetype' or not isinstance(node['value'], list):
                continue
            name = scalar(node['value'], 'name')
            if name not in defaults:
                continue
            textures = [field for field in node['value'] if (field['key'] or '').lower() == 'texturefile']
            if len(textures) != 1:
                raise ValueError(f'宿主图标纹理字段缺失或重复：{relative}:{node["line"]} {name}')
            field = textures[0]
            if field['value'] != defaults[name]:
                edits[field['value_start'], field['end']] = json.dumps(defaults[name])
            touched.add(name)
        if edits:
            updated = span_edit(text, edits)
            parse(updated)
            write(relative, updated.encode(encoding))
    new = {name: value for name, value in defaults.items() if name not in touched}
    if new:
        body = ''.join(f'    spriteType = {{ name = "{name}" texturefile = "{value}" }}\n'
                       for name, value in sorted(new.items()))
        write(f'interface/{prefix}_chassis_default_icons.gfx', ('spriteTypes = {\n' + body + '}\n').encode('utf-8'))
