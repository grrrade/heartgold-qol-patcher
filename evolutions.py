"""Add offline alternatives while preserving every original trade evolution."""

import struct

from nitrofs import file_span, narc_members

LEVELS = {
    61: (37, 186),   # Poliwhirl → Politoed
    64: (37, 65),    # Kadabra → Alakazam
    67: (37, 68),    # Machoke → Machamp
    75: (37, 76),    # Graveler → Golem
    93: (37, 94),    # Haunter → Gengar
    95: (40, 208),   # Onix → Steelix
    112: (48, 464),  # Rhydon → Rhyperior
    117: (40, 230),  # Seadra → Kingdra
    123: (40, 212),  # Scyther → Scizor
    125: (45, 466),  # Electabuzz → Electivire
    126: (45, 467),  # Magmar → Magmortar
    137: (32, 233),  # Porygon → Porygon2
    233: (45, 474),  # Porygon2 → Porygon-Z
    356: (48, 477),  # Dusclops → Dusknoir
}


def patch_evolutions(rom):
    members = narc_members(rom, *file_span(rom, "a/0/3/4"))
    assert len(members) == 508 and all(b - a == 44 for a, b in members)
    trade_rules = {}
    for species, (first, _) in enumerate(members):
        rules = [row for row in struct.iter_unpack("<HHH", rom[first:first + 42]) if row[0]]
        if any(method in (5, 6) for method, _, _ in rules):
            trade_rules[species] = rules
    targets = {species: [target] for species, (_, target) in LEVELS.items()}
    targets.update({79: [199], 366: [367, 368]})
    assert targets == {
        species: [target for method, _, target in rules if method in (5, 6)]
        for species, rules in trade_rules.items()
    }
    for species, original in trade_rules.items():
        if species == 79:
            # Check held King's Rock before Slowpoke's ordinary level evolution.
            rules = [(18, 221, 199), (19, 221, 199), *original]
        elif species == 366:
            # The original day/night held-item methods accept ITEM_NONE as well.
            rules = [*original, (18, 0, 367), (19, 0, 368)]
        else:
            rules = [*original, (4, *LEVELS[species])]
        for slot, rule in enumerate(rules):
            struct.pack_into("<HHH", rom, members[species][0] + 6 * slot, *rule)
