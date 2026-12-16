# How Hearts of Iron IV resolves models, icons and names

[简体中文](routes.zh-CN.md) · [Studio](../README.md)

A technology determines **when** equipment becomes available. Equipment and its archetype determine **where** it can appear. A sprite and visual level lead to the model entity. A separate sprite key leads to a 2D icon. Localization determines the text. These lookups may use different keys in the same window.

## Follow one research unlock

```text
common/technologies/*.txt
  enable_equipments → modern_tank_chassis_7         (UTT 1980)
    common/units/equipment/*.txt
      archetype → modern_tank_chassis
      sprite + visual_level → USA_modern_armor_<level>_entity
        gfx/entities/*.asset → clone → pdxmesh → mesh and textures
      GFX_USA_modern_tank_chassis_7_medium
        interface/*.gfx → texturefile → DDS
      USA_modern_tank_chassis_7 and _short → localisation/*.yml
```

The suffix 7 is a UTT tier, not a calendar conversion. Resolve it from the installed technology table. A parent links equipment progression. Changing the archetype can change battalion eligibility. Creating a separate archetype for each year can isolate lists at the cost of splitting equipment requirements.

## Three import routes

| Studio route | Source of candidates | Trade-off |
| --- | --- | --- |
| E · Named | Same-family equipment, visual levels and localized keys | Research unlocks additional appearances across years. This is the UTT land and air default. |
| A · Hybrid | A named primary plus explicit chassis pools for extras | Extras can stay on a numbered chassis. Individual captions are not guaranteed. |
| B · Pool | Country or default scope → equipment key → pool → models | A numbered key limits scope. A family key broadens it. Repeated captions can receive Roman numerals. |

These letters are Studio conventions. The game reads the generated definitions. Ships use pools. Special projects depend on their host definitions.

### E and year defaults

1. Studio resolves the selected role and technology tier. A manual selection takes precedence over the original UTT registration, followed by service-year matching.
2. The default uses a high level starting at 90000. The concrete equipment and the country sprite alias use the same level. Additional appearances use lower levels and non-buildable auxiliary equipment in the same archetype.
3. The host technology unlocks the production chassis. Its on_research_complete effect sets a country-specific hidden technology. That technology uses enable_equipments for picker entries. The 4.4 UTT catalog also emits 331 shared entries for derived defaults. A matching year can show two appearances.
4. An event can instead call create_equipment_variant to create a design of an existing type. This can add production entries and literal names. It is a different operation from enabling equipment types.

In the UTT tests, displayed model scores fit 10 × visual_level + 79, with observed bonuses of 300 for a match and 200 for a candidate affected by unlock order. For level 490 that gives 4979, 5179 or 5479 with both bonuses. This empirical pattern is not a guaranteed engine formula. Pool weights and icon numbers are separate.

## Where named icons come from

| Surface | Lookup |
| --- | --- |
| Research | Technology artwork registered in interface GFX files |
| Production | Country + concrete equipment + _medium, with host fallback |
| Designer | Equipment-derived candidates or explicit icons in graphic_db pools |
| Saved design | Its recorded icon, including an explicit icon on a preset variant |

The exporter maps GFX_TAG_equipment_medium to a DDS in interface/hm_technology_gallery.gfx. It writes the localized model title into the national equipment key, its short form and the corresponding picker keys in both language replace folders. This gives the model and icon the same caption. The DDS filename does not supply the caption. Other screens using those keys can also change.

Explicit icon pools on _7 and _9 kept their lists separate even with equal weights. Studio clears managed icon pools across numbered tiers and shared scopes while preserving model entries in mixed pools. Research can then add equipment-derived icons to older chassis. An icon's displayed number alone did not predict the selected default. The production binding, saved selection and visible order must be checked separately.

## Read the test markers

Enable localization diagnostics only in a test build. In the generic exporter the following markers identify the key read by a particular screen. A marker identifies a lookup, not a model score.

| Marker | Key or purpose |
| --- | --- |
| test1 / test4 | Family / tank_designer_ + family |
| test2 / test3 / test5 | main_battle_tank_chassis / modern_armor / modern_tank_equipment |
| test100 + tier | Technology |
| test200 + tier | Concrete chassis, for example test207 for tier 7 |
| test300 + tier | derived_variant_name or generated default key |
| test401 / 402 | modern_tank_equipment_1 and its short form |
| test411 / 412 | USA-specific equivalents |
| test500 + tier | Country-specific generated primary caption where applicable |

Review the generated keys if a host overrides the names. The standard named build leaves diagnostics off. Rebuild after host changes because copied equipment data is a build-time snapshot.

[Diagnostic generator](../HIO4%20Studio/kernel/hio4_model_import.py) · [UTT export](../HIO4%20Studio/kernel/hio4_utt_routes.py) · [Registration tree](../HIO4%20Studio/kernel/hio4_registration_tree.py)
