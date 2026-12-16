"""Static evidence for source models registered outside the graphics database."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import re

from hio4_source_graph import iter_source_files
from hio4_source_scan import fields, parse, scalar
from hio4_source_relinks import fingerprint, VARIANT_EFFECTS


SCRIPT_ENTRY = re.compile(r'\b(?:create_equipment_variant|override_model|set_equipment_variant)\s*=')
UNIT_ENTRY = re.compile(r'\b(?:sprite|model)\s*=')
COUNTRY_FILE = re.compile(r'^([A-Z0-9]{3})(?=[ _.-])')
MODEL_VARIANT = re.compile(r'(?:_\d+)?(?:_alt_\d+)?$')


def _read_candidate(job):
    root, path, is_unit = job
    try:
        text = path.read_text(encoding='utf-8-sig')
    except UnicodeError:
        return None, {'file': str(path), 'error': 'Invalid UTF-8 in potential model entry'}
    if (UNIT_ENTRY if is_unit else SCRIPT_ENTRY).search(text):
        return (root, path, text, is_unit), None
    return None, None


def _models_for_sprite(entities, sprites, countries):
    names = defaultdict(list)
    for entity in entities:
        if not entity.endswith('_entity'):
            continue
        base = MODEL_VARIANT.sub('', entity.removesuffix('_entity'))
        candidates = [(None, base)]
        prefix, _, rest = base.partition('_')
        if prefix in countries:
            candidates.append((prefix, rest))
        if '_gfx_' in base:
            candidates.append((None, base.split('_gfx_', 1)[1]))
        for tag, sprite in candidates:
            if sprite in sprites:
                names[sprite].append((entity, tag))
    return names


def script_model_entries(graph, country=None):
    source = graph.roots[-1]
    if source.name.lower() == 'gfx':
        return {}, []
    countries = {
        match[1]
        for root in graph.roots
        for path in (root / 'history/countries').glob('*.txt')
        if (match := COUNTRY_FILE.match(path.name))
    }
    unit_files = {}
    for root in graph.roots:
        for path in iter_source_files(root / 'common/units', root):
            if path.suffix.lower() == '.txt':
                unit_files[path.relative_to(root).as_posix().lower()] = (root, path, True)
    jobs = list(unit_files.values())
    for folder in ('common', 'events', 'history'):
        for path in iter_source_files(source / folder, source):
            rel = path.relative_to(source).as_posix().lower()
            if path.suffix.lower() == '.txt' and not rel.startswith('common/units/'):
                jobs.append((source, path, False))
    entries, sprites, unit_types = defaultdict(list), defaultdict(list), {}
    diagnostics, overrides = [], []
    source_entities = graph.primary_entities

    def add(entity, evidence, only_source=False):
        if not entity:
            return
        if ('entity', entity) not in graph.index and ('entity', entity + '_entity') in graph.index:
            entity += '_entity'
        if only_source and entity not in source_entities:
            return
        if ('entity', entity) not in graph.index and not entity.endswith('_entity'):
            return
        tag = evidence.get('country')
        if country and (tag != country if tag else not re.search(r'(^|_)'+re.escape(country)+r'(_|$)', entity, re.I)):
            return
        if evidence not in entries[entity]:
            entries[entity].append(evidence)

    with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 1)) as executor:
        # Windows worker threads overlap read latency while parsing stays deterministic.
        for start in range(0, len(jobs), 128):
            for result, error in executor.map(_read_candidate, jobs[start:start + 128]):
                if error:
                    diagnostics.append(error)
                if result is None:
                    continue
                root, path, text, is_unit = result
                rel = path.relative_to(root).as_posix()
                try:
                    nodes = parse(text)
                except (ValueError, RecursionError) as exc:
                    diagnostics.append({'file': str(path), 'error': str(exc)})
                    continue

                if is_unit:
                    for wrapper in nodes:
                        if not isinstance(wrapper['value'], list):
                            continue
                        for node in wrapper['value']:
                            data = node['value']
                            if not node['key'] or not isinstance(data, list):
                                continue
                            where = dict(file=rel, line=node['line'], country=None)
                            if wrapper['key'] == 'sub_units':
                                needs = {n['key'] for block in fields(data, 'need') if isinstance(block, list)
                                         for n in block if n['key'] and n['value'] not in ('0', '0.0')}
                                unit_types[node['key']] = needs
                                sprite = scalar(data, 'sprite')
                                if sprite:
                                    sprites[sprite].append(dict(where, kind='unit.sprite',
                                                                unit=node['key'], equipment_candidates=sorted(needs)))
                            elif wrapper['key'] in ('equipments', 'duplicate_archetypes'):
                                if model := scalar(data, 'model'):
                                    add(model, dict(where, kind='equipment.model', equipment=node['key']),
                                        only_source=root != source)
                                if sprite := scalar(data, 'sprite'):
                                    sprites[sprite].append(dict(where, kind='equipment.sprite', equipment=node['key']))
                    continue

                tag = None
                if rel.startswith(('history/countries/', 'history/units/')):
                    match = COUNTRY_FILE.match(path.name)
                    tag = match[1] if match else None

                file_hash = fingerprint(text)

                def scan(items, inherited=None):
                    for node in items:
                        data = node['value']
                        if not isinstance(data, list):
                            continue
                        active = node if node['key'] == 'division_template' else inherited
                        if node['key'] in VARIANT_EFFECTS:
                            for field in data:
                                if field['key'] != 'model' or not isinstance(field['value'], str):
                                    continue
                                model = field['value']
                                add(model, dict(country=tag, equipment=scalar(data, 'type'),
                                                file=rel, line=node['line'], kind=node['key'] + '.model',
                                                site=dict(line=field['line'], token=model, file_sha256=file_hash),
                                                source_name=scalar(data, 'name'), icon=scalar(data, 'icon')))
                        for field in data:
                            if field['key'] == 'override_model' and isinstance(field['value'], str):
                                model = field['value']
                                overrides.append((model, active, dict(country=tag, equipment=scalar(data, 'type'),
                                    file=rel, line=node['line'], kind='override_model',
                                    site=dict(line=field['line'], token=model, file_sha256=file_hash))))
                        scan(data, active)
                if nodes:
                    scan(nodes)
    for model, division, where in overrides:
        if division is not None:
            regiments = {n['key'] for block in fields(division['value'], 'regiments') if isinstance(block, list)
                         for n in block if n['key']}
            where['equipment_candidates'] = sorted({t for regiment in regiments for t in unit_types.get(regiment, ())})
        add(model, where)
    for sprite, models in _models_for_sprite(source_entities, sprites, countries).items():
        evidence = sprites[sprite]
        candidates = sorted({t for item in evidence
                             for t in (item.get('equipment_candidates') or [item.get('equipment')]) if t})
        for entity, tag in sorted(models, key=lambda item: (item[0], item[1] or '')):
            where = dict(evidence[0])
            # A common sprite can service several different equipment roles. Keep one row
            # with all candidates to avoid serializing dozens of copies for each Entity.
            where.pop('equipment', None)
            add(entity, dict(where, country=tag, sprite=sprite, equipment_candidates=candidates,
                             evidence_count=len(evidence)), only_source=True)
    return entries, diagnostics
