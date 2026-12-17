import time

import pytest

from listgrok import Allegiance, ParseError
from listgrok.parsers.official_app.units import build_tree, parse_unit

# Cases citing official_1 to official_10 were trimmed from exports since
# removed from examples/; they remain in git history, e.g.
# `git show 6bc7874:examples/official_app/official_3.txt`.


class TestBuildTree:
    def test_flat_body_has_no_children(self):
        # official_1 Ghostkeel Battlesuit
        roots = build_tree(
            [
                "  • 1x Battlesuit Support System",
                "  • 1x Fusion collider",
                "  • 1x Ghostkeel fists",
            ]
        )

        assert [node.text for node in roots] == [
            "1x Battlesuit Support System",
            "1x Fusion collider",
            "1x Ghostkeel fists",
        ]
        assert all(node.children == [] for node in roots)

    def test_bullet_run_body_nests_runs_under_the_last_counted_root(self):
        # official_3 Gretchin: the newer dialect writes every line at column
        # zero; a bulleted line followed by another bulleted line is a root,
        # and a bullet-then-plain run holds the wargear of the root above it.
        roots = build_tree(
            [
                "• 10x Gretchin",
                "• 10x Close combat weapon",
                "10x Grot blasta",
                "• 1x Runtherd",
                "• 1x Runtherd tools",
                "1x Slugga",
            ]
        )

        assert [node.text for node in roots] == ["10x Gretchin", "1x Runtherd"]
        assert [child.text for child in roots[0].children] == [
            "10x Close combat weapon",
            "10x Grot blasta",
        ]
        assert [child.text for child in roots[1].children] == [
            "1x Runtherd tools",
            "1x Slugga",
        ]

    def test_bullet_run_after_a_keyword_root_stays_flat(self):
        # official_3 Wazdakka Gutsmek: "Warlord" is a root, but the wargear
        # run after it must not nest beneath it — the unit is a single model.
        roots = build_tree(
            [
                "• Warlord",
                "• 1x Fixit’s wrench",
                "1x Grabba dragga",
            ]
        )

        assert [node.text for node in roots] == [
            "Warlord",
            "1x Fixit’s wrench",
            "1x Grabba dragga",
        ]
        assert all(node.children == [] for node in roots)

    def test_unindented_hollow_bullets_nest_under_the_solid_bullet_above(self):
        # official_9 Allarus Custodians: the body has lost its indentation
        # but keeps the glyphs — "•" for a model set, "◦" for its
        # wargear — so the glyph, not a bullet run, decides nesting.
        roots = build_tree(
            [
                "• Attached as: Bodyguard",
                "• 3x Allarus Custodians",
                "◦ 3x Balistus Grenade Launcher",
                "◦ 3x Guardian Spear",
                "◦ 1x Vexilla",
            ]
        )

        assert [node.text for node in roots] == [
            "Attached as: Bodyguard",
            "3x Allarus Custodians",
        ]
        assert roots[0].children == []
        assert [child.text for child in roots[1].children] == [
            "3x Balistus Grenade Launcher",
            "3x Guardian Spear",
            "1x Vexilla",
        ]

    def test_unindented_solid_bullets_alone_stay_flat(self):
        # official_9 Trajann Valoris: a single-model body with no "◦" line is
        # flat wargear, not a bullet run of model sets.
        roots = build_tree(
            [
                "• Attached as: Leader (Character)",
                "• Warlord",
                "• 1x Eagle’s Scream",
                "• 1x Watcher’s Axe",
            ]
        )

        assert [node.text for node in roots] == [
            "Attached as: Leader (Character)",
            "Warlord",
            "1x Eagle’s Scream",
            "1x Watcher’s Axe",
        ]
        assert all(node.children == [] for node in roots)

    def test_deeper_indent_nests(self):
        # official_1 Vespid Stingwings
        roots = build_tree(
            [
                "  • 1x Vespid Strain Leader",
                "     ◦ 1x Neutron blaster",
                "     ◦ 1x Stingwing claws",
                "  • 4x Vespid Stingwing",
                "     ◦ 4x Neutron blaster",
            ]
        )

        assert len(roots) == 2
        assert roots[0].text == "1x Vespid Strain Leader"
        assert [child.text for child in roots[0].children] == [
            "1x Neutron blaster",
            "1x Stingwing claws",
        ]
        assert roots[1].text == "4x Vespid Stingwing"
        assert [child.text for child in roots[1].children] == ["4x Neutron blaster"]

    def test_unbulleted_continuation_line_is_a_sibling(self):
        # official_4 Chaos Terminator Squad: app v2.6.0 (144) continues a
        # bulleted list with plain lines aligned under the first one's text.
        roots = build_tree(
            [
                "• Attached as: Bodyguard",
                "  • 1x Terminator Champion",
                "    • 1x Accursed weapon",
                "      1x Combi-bolter",
                "  • 9x Chaos Terminator",
                "    • 9x Accursed weapon",
                "      9x Combi-bolter",
            ]
        )

        # The out-dented "Attached as:" line takes no children.
        assert [node.text for node in roots] == [
            "Attached as: Bodyguard",
            "1x Terminator Champion",
            "9x Chaos Terminator",
        ]
        assert roots[0].children == []
        assert [child.text for child in roots[1].children] == [
            "1x Accursed weapon",
            "1x Combi-bolter",
        ]
        assert [child.text for child in roots[2].children] == [
            "9x Accursed weapon",
            "9x Combi-bolter",
        ]

    def test_out_dented_pick_takes_no_children(self):
        # official_4's out-dented "Attached as:" layout, with a pick in that
        # position: the wargear below it belongs to the unit, not the pick.
        unit = parse_unit(
            [
                "Chaos Lord (100 Points)",
                "• Mark of Chaos: Khorne",
                "  • 1x Bolt pistol",
                "    1x Chainsword",
            ],
            "CHARACTERS",
        )

        assert unit.allegiances == [Allegiance(group="Mark of Chaos", name="Khorne")]
        assert unit.composition[0].wargear == {"Bolt pistol": 1, "Chainsword": 1}
        assert unit.decorations == []


class TestParseUnit:
    def test_single_model_unit_gets_one_implicit_model_set(self):
        # official_1 Ghostkeel Battlesuit
        unit = parse_unit(
            [
                "Ghostkeel Battlesuit (150 Points)",
                "  • 1x Battlesuit Support System",
                "  • 1x Fusion collider",
                "  • 1x Ghostkeel fists",
                "  • 1x Twin fusion blaster",
            ],
            "OTHER DATASHEETS",
        )

        assert unit.name == "Ghostkeel Battlesuit"
        assert unit.points == 150
        assert unit.sheet_type == "OTHER DATASHEETS"
        assert unit.attachment is None
        assert len(unit.composition) == 1
        assert unit.composition[0].name == "Ghostkeel Battlesuit"
        assert unit.composition[0].num_models == 1
        assert unit.composition[0].wargear == {
            "Battlesuit Support System": 1,
            "Fusion collider": 1,
            "Ghostkeel fists": 1,
            "Twin fusion blaster": 1,
        }

    def test_multi_model_unit_gets_one_model_set_per_root(self):
        # official_1 Kroot Carnivores
        unit = parse_unit(
            [
                "Kroot Carnivores (65 Points)",
                "  • 1x Long-quill",
                "     ◦ 1x Close combat weapon",
                "     ◦ 1x Kroot pistol",
                "     ◦ 1x Kroot rifle",
                "  • 9x Kroot Carnivore",
                "     ◦ 9x Close combat weapon",
                "     ◦ 9x Kroot rifle",
            ],
            "OTHER DATASHEETS",
        )

        assert len(unit.composition) == 2
        assert unit.composition[0].name == "Long-quill"
        assert unit.composition[0].num_models == 1
        assert unit.composition[0].wargear == {
            "Close combat weapon": 1,
            "Kroot pistol": 1,
            "Kroot rifle": 1,
        }
        assert unit.composition[1].name == "Kroot Carnivore"
        assert unit.composition[1].num_models == 9
        assert unit.composition[1].wargear == {
            "Close combat weapon": 9,
            "Kroot rifle": 9,
        }

    def test_warlord_and_attachment_and_repeated_wargear(self):
        # official_1 Commander in Enforcer Battlesuit: the app writes the four
        # missile pods as two lines.
        unit = parse_unit(
            [
                "Commander in Enforcer Battlesuit (80 Points)",
                "  • Attached as: Leader (Character)",
                "  • Warlord",
                "  • 1x Battlesuit fists",
                "  • 1x Missile pod",
                "  • 3x Missile pod",
                "  • 2x Shield Drone",
            ],
            "ATTACHED UNITS",
        )

        assert unit.is_warlord
        assert unit.attachment is not None
        assert unit.attachment.role == "Leader"
        assert unit.attachment.role_detail == "Character"
        assert unit.attachment.group == ""  # stamped by the fold, not here
        assert unit.composition[0].wargear == {
            "Battlesuit fists": 1,
            "Missile pod": 4,
            "Shield Drone": 2,
        }

    def test_bodyguard_attachment_with_empty_detail(self):
        # official_1 Crisis Fireknife Battlesuits
        unit = parse_unit(
            [
                "Crisis Fireknife Battlesuits (130 Points)",
                "  • Attached as: Bodyguard ()",
                "  • 1x Crisis Fireknife Shas’vre",
                "     ◦ 1x Battlesuit fists",
                "  • 2x Crisis Fireknife Shas’ui",
                "     ◦ 2x Battlesuit fists",
            ],
            "ATTACHED UNITS",
        )

        assert unit.attachment is not None
        assert unit.attachment.role == "Bodyguard"
        assert unit.attachment.role_detail == ""
        assert len(unit.composition) == 2

    def test_bullet_run_unit_gets_one_model_set_per_root(self):
        # official_3 Flash Gitz: a childless bulleted root (Ammo Runt) is
        # still a model set, and the enhancement is lifted from the runs.
        unit = parse_unit(
            [
                "Flash Gitz (165 points)",
                "• 1x Ammo Runt",
                "• Enhancement: Dead Shiny Shootas (Upgrade)",
                "• 1x Kaptin",
                "• 1x Choppa",
                "1x Snazzgun",
                "• 9x Flash Git",
                "• 9x Choppa",
                "9x Snazzgun",
            ],
            "OTHER DATASHEETS",
        )

        assert unit.enhancement == "Dead Shiny Shootas (Upgrade)"
        assert [(ms.name, ms.num_models, ms.wargear) for ms in unit.composition] == [
            ("Ammo Runt", 1, {}),
            ("Kaptin", 1, {"Choppa": 1, "Snazzgun": 1}),
            ("Flash Git", 9, {"Choppa": 9, "Snazzgun": 9}),
        ]

    def test_attached_as_without_parenthetical(self):
        # official_3 Gretchin: the newer dialect writes "Attached as:
        # Bodyguard" with no parenthetical at all.
        unit = parse_unit(
            [
                "Gretchin (45 points)",
                "• Attached as: Bodyguard",
                "• 10x Gretchin",
                "• 10x Grot blasta",
            ],
            "ATTACHED UNITS",
        )

        assert unit.attachment is not None
        assert unit.attachment.role == "Bodyguard"
        assert unit.attachment.role_detail == ""

    def test_count_less_body_lines_become_decorations(self):
        # official_3 Wartrakk: bare wargear names, no bullets and no "Nx".
        # They are kept as decorations rather than given fabricated counts.
        unit = parse_unit(
            [
                "Wartrakk (60 points)",
                "Choppas",
                "Kustom Shoota",
                "Rokkits",
            ],
            "OTHER DATASHEETS",
        )

        assert unit.decorations == ["Choppas", "Kustom Shoota", "Rokkits"]
        assert [(ms.name, ms.num_models, ms.wargear) for ms in unit.composition] == [
            ("Wartrakk", 1, {})
        ]

    def test_enhancement_keeps_its_parenthetical(self):
        # official_2 Captain in Terminator Armour
        unit = parse_unit(
            [
                "Captain in Terminator Armour (100 Points)",
                "  • 1x Combi-weapon",
                "  • 1x Relic fist",
                "  • Enhancements: Thirst for Glory (Upgrade)",
            ],
            "CHARACTERS",
        )

        assert unit.enhancement == "Thirst for Glory (Upgrade)"
        assert unit.composition[0].wargear == {"Combi-weapon": 1, "Relic fist": 1}

    def test_singular_enhancement_label_is_accepted(self):
        unit = parse_unit(
            [
                "Captain in Terminator Armour (100 Points)",
                "  • 1x Combi-weapon",
                "  • Enhancement: Thirst for Glory",
            ],
            "CHARACTERS",
        )

        assert unit.enhancement == "Thirst for Glory"

    def test_warlord_nested_under_a_model_set_is_lifted(self):
        # official_11 Militarum Tempestus Command Squad: in a multi-model unit
        # the app puts "Warlord" under the model that carries it.
        unit = parse_unit(
            [
                "Militarum Tempestus Command Squad (85 Points)",
                "  • Attached as: Leader (Character)",
                "  • 4x Tempestus Scion",
                "     ◦ 4x Close combat weapon",
                "  • 1x Tempestor Prime",
                "     • Warlord",
                "     ◦ 1x Command Rod",
            ],
            "ATTACHED UNITS",
        )

        assert unit.is_warlord is True
        assert unit.decorations == []
        assert unit.composition[1].name == "Tempestor Prime"
        assert unit.composition[1].wargear == {"Command Rod": 1}

    def test_unindented_warlord_does_not_take_the_wargear_below_it(self):
        # official_11 Militarum Tempestus Command Squad with the indentation
        # stripped, as the unindented lvo2026 exports write it: the "◦" line
        # after "• Warlord" is the Tempestor Prime's wargear, not Warlord's.
        unit = parse_unit(
            [
                "Militarum Tempestus Command Squad (85 Points)",
                "• Attached as: Leader (Character)",
                "• 4x Tempestus Scion",
                "◦ 4x Close combat weapon",
                "• 1x Tempestor Prime",
                "• Warlord",
                "◦ 1x Command Rod",
            ],
            "ATTACHED UNITS",
        )

        assert unit.is_warlord is True
        assert unit.decorations == []
        assert unit.composition[1].name == "Tempestor Prime"
        assert unit.composition[1].wargear == {"Command Rod": 1}

    def test_unindented_note_does_not_swallow_the_wargear_below_it(self):
        # official_11 Militarum Tempestus Command Squad, unindented, with a
        # hand annotation where "• Warlord" was: the note stays a decoration
        # and the "◦" line is still the Tempestor Prime's wargear.
        unit = parse_unit(
            [
                "Militarum Tempestus Command Squad (85 Points)",
                "• 4x Tempestus Scion",
                "◦ 4x Close combat weapon",
                "• 1x Tempestor Prime",
                "• Note: deep strike",
                "◦ 1x Command Rod",
            ],
            "OTHER DATASHEETS",
        )

        assert unit.decorations == ["Note: deep strike"]
        assert unit.composition[1].name == "Tempestor Prime"
        assert unit.composition[1].wargear == {"Command Rod": 1}

    def test_enhancement_nested_under_a_model_set_is_lifted(self):
        # official_25 Company Heroes: the Ancient carries the enhancement.
        unit = parse_unit(
            [
                "Company Heroes (145 Points)",
                "  • 1x Company Champion",
                "     ◦ 1x Master-crafted Power Weapon",
                "  • 1x Ancient",
                "     ◦ 1x Combat Knife",
                "     ◦ Enhancements: Imperium’s Sword",
            ],
            "CHARACTERS",
        )

        assert unit.enhancement == "Imperium’s Sword"
        assert unit.decorations == []
        assert unit.composition[1].wargear == {"Combat Knife": 1}

    def test_unrecognised_body_line_becomes_a_decoration(self):
        unit = parse_unit(
            [
                "Ghostkeel Battlesuit (150 Points)",
                "  • Something odd",
                "  • 1x Ghostkeel fists",
            ],
            "OTHER DATASHEETS",
        )

        assert unit.decorations == ["Something odd"]
        assert unit.composition[0].wargear == {"Ghostkeel fists": 1}

    def test_group_and_pick_line_is_an_allegiance(self):
        # Synthetic, in the shape of official_15's "Mark of Chaos: <god>".
        unit = parse_unit(
            [
                "Ghostkeel Battlesuit (150 Points)",
                "  • Daemonic Allegiance: Tzeentch",
                "  • 1x Ghostkeel fists",
            ],
            "OTHER DATASHEETS",
        )

        assert unit.allegiances == [
            Allegiance(group="Daemonic Allegiance", name="Tzeentch")
        ]
        assert unit.decorations == []
        assert unit.composition[0].wargear == {"Ghostkeel fists": 1}

    @pytest.mark.parametrize(
        "line",
        [
            "Mark of\u00a0Chaos: Khorne",
            "Mark of  Chaos: Khorne",
            "Mark of\u00a0Chaos\u00a0: Khorne",
            # French typography sets a narrow no-break space before a colon.
            "Mark of Chaos\u202f: Khorne",
            "Mark of\tChaos: Khorne",
        ],
    )
    def test_pick_group_spacing_is_normalised(self, line):
        # The localised exports use no-break spaces (CLAUDE.md); the group
        # is read with plain single spaces so it compares like the English.
        unit = parse_unit(
            [
                "Chaos Rhino (75 Points)",
                f"  • {line}",
                "  • 1x Havoc launcher",
            ],
            "OTHER DATASHEETS",
        )

        assert unit.allegiances == [Allegiance(group="Mark of Chaos", name="Khorne")]
        assert unit.decorations == []

    def test_allegiance_beside_warlord_in_a_compact_body(self):
        # official_32: the pick and Warlord as bullet roots above a plain run.
        unit = parse_unit(
            [
                "War Dog Brigand (135 points)",
                "• Houndpack Lance Keyword: Character",
                "• Warlord",
                "• 1x Armoured feet",
                "1x Avenger chaincannon",
            ],
            "CHARACTERS",
        )

        assert unit.allegiances == [
            Allegiance(group="Houndpack Lance Keyword", name="Character")
        ]
        assert unit.is_warlord
        assert unit.decorations == []
        assert unit.composition[0].wargear == {
            "Armoured feet": 1,
            "Avenger chaincannon": 1,
        }

    def test_allegiance_in_a_glyph_body_is_not_a_model_set(self):
        # With every line bulleted, a pick above "◦" wargear must not take it.
        unit = parse_unit(
            [
                "Chosen (140 Points)",
                "• Mark of Chaos : Khorne",
                "• 1x Chosen Champion",
                "◦ 1x Boltgun",
                "• 4x Chosen",
                "◦ 4x Boltgun",
            ],
            "OTHER DATASHEETS",
        )

        assert unit.allegiances == [Allegiance(group="Mark of Chaos", name="Khorne")]
        assert [m.name for m in unit.composition] == ["Chosen Champion", "Chosen"]
        assert unit.composition[0].wargear == {"Boltgun": 1}

    @pytest.mark.parametrize(
        "line",
        [
            # Issue #58: a hand annotation, a URL and an unknown-locale label.
            "Note: deep strike turn 2",
            "https://example.com/list",
            "Mejora: X",
            # A pick's group starts with a capital and its colon is spaced.
            "my notes: deep strike turn 2",
            "Mark of Chaos:Khorne",
            # More words than any group GW prints.
            "Deep strike this unit on turn two: yes",
            # GW's groups are title case: every word after the first is
            # capitalised or a short connector ("Mark of Chaos").
            "Deep strike on turn: two",
            "Note to self: deep strike",
        ],
    )
    def test_non_pick_colon_line_becomes_a_decoration(self, line):
        unit = parse_unit(
            [
                "Ghostkeel Battlesuit (150 Points)",
                f"  • {line}",
                "  • 1x Ghostkeel fists",
            ],
            "OTHER DATASHEETS",
        )

        assert unit.allegiances == []
        assert unit.decorations == [line]
        assert unit.composition[0].wargear == {"Ghostkeel fists": 1}

    def test_wargear_with_a_colon_stays_wargear(self):
        unit = parse_unit(
            [
                "Test Unit (50 Points)",
                "  • 1x Test cannon: focused",
            ],
            "OTHER DATASHEETS",
        )

        assert unit.allegiances == []
        assert unit.composition[0].wargear == {"Test cannon: focused": 1}

    def test_unrecognised_nested_root_becomes_a_decoration(self):
        # Synthetic: a model-set root that is not "Nx name" becomes a
        # decoration, not a UnitComposition with num_models=None. With no
        # model set before it, its wargear is kept as a decoration too.
        unit = parse_unit(
            [
                "Kroot Carnivores (65 Points)",
                "  • Something odd",
                "     ◦ 1x Kroot rifle",
                "  • 9x Kroot Carnivore",
                "     ◦ 9x Kroot rifle",
            ],
            "OTHER DATASHEETS",
        )

        assert unit.decorations == ["Something odd", "1x Kroot rifle"]
        assert len(unit.composition) == 1
        assert unit.composition[0].name == "Kroot Carnivore"
        assert unit.composition[0].num_models == 9
        assert unit.composition[0].wargear == {"Kroot rifle": 9}

    def test_wargear_under_an_uncounted_root_is_not_credited_elsewhere(self):
        # Synthetic: in an indented body the nesting is explicit, so the
        # wargear under a root that is not "Nx" is not the model set's above.
        unit = parse_unit(
            [
                "Plague Marines (90 Points)",
                "  • 4x Plague Marine",
                "     ◦ 4x Boltgun",
                "  • Plague Champion",
                "     ◦ 1x Power fist",
            ],
            "BATTLELINE",
        )

        assert unit.decorations == ["Plague Champion", "1x Power fist"]
        assert len(unit.composition) == 1
        assert unit.composition[0].wargear == {"Boltgun": 4}

    def test_note_shallower_than_the_body_keeps_the_implicit_model_set(self):
        # Synthetic: a hand note one level out from a single-model body holds
        # the lines below it; the unit still gets its implicit model set.
        unit = parse_unit(
            [
                "Chaos Lord (90 Points)",
                "• Note: deep strike",
                "  • Warlord",
                "  • 1x Bolt pistol",
            ],
            "CHARACTERS",
        )

        assert unit.is_warlord
        assert unit.decorations == ["Note: deep strike"]
        assert len(unit.composition) == 1
        assert unit.composition[0].name == "Chaos Lord"
        assert unit.composition[0].wargear == {"Bolt pistol": 1}

    def test_note_shallower_than_a_multi_model_body_keeps_its_model_sets(self):
        # Synthetic: a hand note one level out from model sets that hold
        # wargear does not turn them into wargear of an implicit model set.
        unit = parse_unit(
            [
                "Plague Marines (90 Points)",
                "• Note: deep strike",
                "  • 4x Plague Marine",
                "     ◦ 4x Boltgun",
                "  • 1x Plague Champion",
                "     ◦ 1x Power fist",
            ],
            "BATTLELINE",
        )

        assert unit.decorations == ["Note: deep strike"]
        assert [(m.name, m.num_models, m.wargear) for m in unit.composition] == [
            ("Plague Marine", 4, {"Boltgun": 4}),
            ("Plague Champion", 1, {"Power fist": 1}),
        ]

    def test_multi_word_note_does_not_take_the_wargear_below_it(self):
        # Synthetic: a note at the model-set level is not a pick, so the
        # wargear nested under it is not a model set of its own.
        unit = parse_unit(
            [
                "Plague Marines (90 Points)",
                "  • 4x Plague Marine",
                "     ◦ 4x Boltgun",
                "  • Deep strike on turn: two",
                "     ◦ 1x Power fist",
            ],
            "BATTLELINE",
        )

        assert unit.allegiances == []
        assert unit.decorations == ["Deep strike on turn: two", "1x Power fist"]
        assert len(unit.composition) == 1
        assert unit.composition[0].wargear == {"Boltgun": 4}

    def test_glyph_wargear_under_an_uncounted_line_is_not_credited_elsewhere(self):
        # Synthetic: the glyph form of
        # test_wargear_under_an_uncounted_root_is_not_credited_elsewhere.
        unit = parse_unit(
            [
                "Plague Marines (90 Points)",
                "• 4x Plague Marine",
                "◦ 4x Boltgun",
                "• Plague Champion",
                "◦ 1x Power fist",
            ],
            "BATTLELINE",
        )

        assert unit.decorations == ["Plague Champion", "1x Power fist"]
        assert len(unit.composition) == 1
        assert unit.composition[0].wargear == {"Boltgun": 4}

    @pytest.mark.parametrize(
        "line",
        [
            "Attached as: Leader (Character)",
            "Attachée en tant que : Meneur (Personnage)",
            "Angeschlossen als: Anführer (Charaktermodell)",
        ],
    )
    def test_attached_as_with_no_break_spaces_is_an_attachment(self, line):
        # The localised exports use no-break spaces (CLAUDE.md); the label
        # must not fall through to the allegiance pick it is shaped like.
        unit = parse_unit(["Mek (55 Points)", f"• {line}", "• 1x Outils de Mek"], "")

        assert unit.allegiances == []
        assert unit.attachment is not None
        assert (unit.attachment.role, unit.attachment.role_detail) == (
            "Leader",
            "Character",
        )

    @pytest.mark.parametrize(
        "line,role,detail",
        [
            # listhammer_orks_fr, listhammer_adeptus_mechanicus_fr.
            ("Attachée en tant que : Meneur (Personnage)", "Leader", "Character"),
            ("Attachée en tant que : Appui (Personnage)", "Support", "Character"),
            (
                "Attachée en tant que : Meneur (Personnage, Ligne)",
                "Leader",
                "Character, Battleline",
            ),
            ("Attachée en tant que : Gardes du Corps", "Bodyguard", ""),
            (
                "Attachée en tant que : Gardes du Corps (Ligne)",
                "Bodyguard",
                "Battleline",
            ),
            # listhammer_world_eaters_de, and another German Listhammer list.
            ("Angeschlossen als: Anführer (Charaktermodell)", "Leader", "Character"),
            (
                "Angeschlossen als: Leibwächter (Linientruppen)",
                "Bodyguard",
                "Battleline",
            ),
            ("Angeschlossen als: Leibwächter", "Bodyguard", ""),
            # The German app's "Support" role, from its string resources.
            (
                "Angeschlossen als: Unterstützung (Charaktermodell)",
                "Support",
                "Character",
            ),
        ],
    )
    def test_localised_attached_as_is_normalised_to_english(self, line, role, detail):
        unit = parse_unit(["Mek (55 Points)", f"• {line}", "• 1x Outils de Mek"], "")

        assert unit.attachment is not None
        assert (unit.attachment.role, unit.attachment.role_detail) == (role, detail)

    def test_unknown_attached_as_role_is_kept_verbatim(self):
        # Synthetic: a role outside the translation table is not guessed at.
        unit = parse_unit(
            ["Captain (80 Points)", "  • Attached as: Escort (Elite)"], "CHARACTERS"
        )

        assert unit.attachment is not None
        assert (unit.attachment.role, unit.attachment.role_detail) == (
            "Escort",
            "Elite",
        )

    @pytest.mark.parametrize(
        "warlord,enhancement",
        [
            # listhammer_adeptus_mechanicus_fr, listhammer_orks_fr.
            ("Seigneur de Guerre", "Optimisation : Necromechanic"),
            ("Seigneur de Guerre", "Optimisations : Necromechanic"),
            # listhammer_imperial_knights_de, and another German Listhammer list.
            ("Kriegsherr", "Verbesserungen: Necromechanic"),
            ("Kriegsherr", "Verbesserung: Necromechanic"),
        ],
    )
    def test_localised_warlord_and_enhancement_are_lifted(self, warlord, enhancement):
        unit = parse_unit(
            [
                "Tech-Priest Enginseer (75 points)",
                f"• {warlord}",
                "• 1x Mechanicus pistol",
                f"• {enhancement}",
            ],
            "PERSONNAGES",
        )

        assert unit.is_warlord
        assert unit.enhancement == "Necromechanic"
        assert unit.decorations == []

    def test_footnote_marker_is_dropped_from_the_unit_header(self):
        # listhammer_chaos_knights War Dog Karnivore.
        unit = parse_unit(
            ["War Dog Karnivore (145 Points)*", "• 1x Slaughterclaw"], "CHARACTERS"
        )

        assert unit.name == "War Dog Karnivore"
        assert unit.points == 145

    @pytest.mark.parametrize("points", ["2.000", "2\u202f000", "2'000"])
    def test_separator_formatted_unit_points(self, points):
        unit = parse_unit([f"Titanic Thing ({points} Points)"], "CHARACTERS")

        assert unit.points == 2000

    def test_punkte_unit_points(self):
        # listhammer_world_eaters_de.
        unit = parse_unit(["Angron (330 Punkte)", "• Kriegsherr"], "CHARAKTERMODELLE")

        assert unit.points == 330

    def test_comma_formatted_unit_points(self):
        unit = parse_unit(
            ["Titanic Thing (1,000 Points)", "  • 1x Big gun"], "CHARACTERS"
        )

        assert unit.points == 1000

    def test_unparseable_header_raises(self):
        with pytest.raises(ParseError):
            parse_unit(["Ghostkeel Battlesuit", "  • 1x Ghostkeel fists"], "CHARACTERS")

    def test_empty_block_raises(self):
        with pytest.raises(ParseError):
            parse_unit([], "CHARACTERS")

    def test_attached_as_with_a_long_whitespace_run_parses_in_linear_time(self):
        # Crafted input, not an export: the role and the "\s*" after it both
        # matched spaces, so a line that fails to match (the unclosed "(")
        # took ~10s to reject.
        line = "Attached as: Leader" + " " * 20_000 + "Character("

        start = time.perf_counter()
        unit = parse_unit(["Captain (80 Points)", "  • " + line], "CHARACTERS")

        assert time.perf_counter() - start < 1
        assert unit.attachment is None
        assert unit.decorations == [line]

    def test_oversized_wargear_count_is_a_decoration(self):
        # Crafted input, not an export: a count past Python's 4300-digit int()
        # limit used to escape as ValueError; it is not "Nx" wargear.
        line = "9" * 5000 + "x Bolt pistol"

        unit = parse_unit(["Captain (80 Points)", "  • " + line], "CHARACTERS")

        assert unit.decorations == [line]

    def test_oversized_unit_points_raises(self):
        with pytest.raises(ParseError):
            parse_unit(["Captain (" + "9" * 5000 + " Points)"], "CHARACTERS")
