# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.3.0] - 2026-12-16

### Added

- `Unit.allegiances` holds a unit's allegiance-style picks, one `Allegiance`
  (`group`, `name`) per `<group>: <name>` body line of an official-app export
  (`Mark of Chaos: Khorne`, `Houndpack Lance Keyword: Character`). These lines
  used to land in `decorations`, which now keeps only lines listgrok can't
  classify. A line counts as a pick only if its group is 2–5 title-case words
  (`Mark of Chaos`) and a space follows the colon, so a hand note
  (`Note: deep strike`, `Deep strike on turn: two`) or a URL stays a
  decoration.

### Fixed

- An `Attached as:` line whose words are split by no-break spaces (as in the
  localised exports) now sets `Unit.attachment`; it used to be a decoration.
- A hand note in an official-app unit body no longer costs wargear or model
  sets. Unindented, the `◦` wargear after `• Note: …` stays with the model set
  above it instead of being dropped. Indented one level out from the body,
  the note no longer hides the model sets under it, which left the unit with
  none.
- In an unindented official-app body, the `◦` wargear under a `•` model line
  without a count is kept as decorations instead of being dropped.

## [0.2.0] - 2026-11-26

### Added

- French and German official-app exports parse: translated labels (detachment
  line, group headings, `Attached as:`, `Warlord`, `Enhancement(s):`, army
  sizes, joiners, footer) are recognised, and attached-as roles and details are
  normalised to English. Point totals with locale thousands separators
  (`2.000`, `2'000`, no-break spaces) parse.
- `ArmyList.validation_errors` holds the app's own `ERRORS` block, and a
  footnote the app prints below a `*`-marked unit lands in that unit's
  `decorations`.
- New Recruit's GW-style export parses: its `Exported with New Recruit …` footer,
  an absent army-size line (`army_size` stays `""`, `army_size_points` `None`),
  and no blank line after a group heading or between units. A section heading,
  group heading or footer straight after a unit now starts its own block rather
  than landing in that unit's `decorations`, and a heading straight after the
  header block is no longer read as a header line.
- A `====` underline beneath an `Attached unit N` or section heading is dropped
  rather than raising `Unrecognised lone line`.
- Python 3.15 is tested in CI and listed in the package classifiers.
- `parse_list()` also parses New Recruit's WTC-format export, falling back to
  it when the official-app parser rejects the input. Leader/bodyguard pairs
  become `Attachment` groups named `Attached unit N`. `super_faction` holds
  the parent faction under the official app's name for it (`Space Marines`
  for Black Templars), not the Imperium/Chaos/Xenos alliance.

### Changed

- A header with no army-size line now raises `ParseError` when a leftover line is
  a bare army-size name (`Strike Force`), rather than mapping it as the
  disposition. A unit header fused into an unindented (compact) unit body raises
  rather than becoming that unit's decorations.
- When no parser understands the input, the `ParseError` message names each
  parser's reason.

### Fixed

- An Oxford comma in a detachment line ("A, B, and C") no longer yields a
  detachment named "and C".

## [0.1.2] - 2026-10-28

### Security

- Crafted exports can no longer stall `parse_list`: a detachment line with
  thousands of joiners, or a long run of whitespace in an army name, unit
  header or `Attached as:` line, used to take seconds to minutes and now
  parses in linear time.
- Point totals and `Nx` counts too long for `int()` (over 4300 digits) no
  longer escape as `ValueError`. An oversized point total raises `ParseError`;
  an oversized `Nx` line lands in `decorations`.

## [0.1.1] - 2026-10-28

### Fixed

- Detachment lines joined by a bare "and" (`A and B`) are split into separate
  detachments; detachment names that themselves contain a joiner (e.g.
  `Legends of Saga and Song`, `Ordo Xenos, Alien Hunters`) are kept whole.
- Army names containing a blank line no longer fail to parse.
- Exports from app v2.6.0 (144), which out-dent `Attached as:` and continue
  bulleted lists with unbulleted lines, now parse with the correct nesting.
- A trailing space no longer ends up on the army name when the export puts two
  spaces before its `(N Points)` suffix.
- Unit bodies that lost their indentation but keep their `•`/`◦` bullets no
  longer have wargear misread as model sets.

## [0.1.0] - 2026-07-31

### Added

- `parse_list()` parses Warhammer 40k 11th edition army lists exported from
  the official app — both the classic and compact export dialects — into a
  common data model.
- Data model dataclasses: `ArmyList`, `Unit`, `UnitComposition`, `Attachment`,
  each with a stable-keyed `to_dict()`.
- `ParseError` raised on input the parser does not understand, rather than
  returning a half-filled `ArmyList`.
- Fully typed package (`py.typed`), zero runtime dependencies,
  Python 3.10–3.14.

[Unreleased]: https://github.com/powens/listgrok/compare/v0.3.0...HEAD
[0.3.0]: https://github.com/powens/listgrok/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/powens/listgrok/compare/v0.1.2...v0.2.0
[0.1.2]: https://github.com/powens/listgrok/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/powens/listgrok/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/powens/listgrok/releases/tag/v0.1.0
