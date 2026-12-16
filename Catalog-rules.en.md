# Catalog rules and AI review

Version 4.3.28 applies the same catalog policy to existing projects, edits and imported records for vanilla and UTT. See the [full Chinese specification](Catalog-rules.md) and [host mappings](Host-mappings.md).

## Local processing

1. Read source registrations and resolve candidate roles. A unique reverse match can be filled locally. Map a confirmed real-world role to one or more game roles for the selected host. Game targets do not require duplicate source models.
2. Levels I–III describe the taxonomy, IV the series and V the family. Match normalized spelling, spacing and dashes. Preserve distinct variants such as F-16A and F-16C. Use model code, proper name and variant suffix in that order where supported by the labels.
3. Merge only matching alphanumeric base names within the same country, recipients, roles, routes, numbering segment, series and family label. Skip ambiguous, deleted, unmapped or oversized groups. Keep model IDs, icon links, independent names and technology overrides. One base plus nine derivatives fit a numbering block.
4. Resolve clone chains, mesh files, material overrides, textures and attachments. Use content hashes for visual identity. Distinct skins, recipient sets, routes and manual tier choices stay separate. Missing or ambiguous resources cannot prove identity. Retain merged source history.
5. Sort series and families chronologically using service years with source or technology fallback. Keep bases first. Display order, formal numbering and visual levels are separate. Reports preserve catalog order within countries.
6. Manual technology choices take priority. Preserve matching original UTT tiers. Other members inherit the base tier unless pinned. Automatic entries use the preceding available tier. UTT preferred defaults stay on their selected or fallback tier. Only a spare, unpinned candidate between adjacent tiers can fill an empty next tier. Two M109 members are defaults in 1965 and 1970. A single slot cannot have two defaults.

## Human and AI decisions

No AI service is required for catalog arithmetic, file matching, sorting, validation, staging, backup or publishing. Optional conflict analysis and classification review are user-triggered. They do not automatically research historical names, verify service dates or publish changes. A reviewer can use external research to resolve uncertain names, translations, family relationships and ambiguous roles. Preserve evidence and approve uncertain decisions before applying them. Missing resources require a valid source path. Verify actual picker behavior, mod conflicts and save compatibility in game.

The bundled sample contains 963 models in 935 families, 870 icon records and 1,059 named registrations, including 961 with icons. The four newly consolidated groups are T-55A, Mirage F-1, MiG-29 and MiG-25. Separate Iltis series remain distinct.
