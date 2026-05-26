# Changelog

All notable changes to AI Skill Governance will be documented in this file.

## [0.3.0] - 2026-05-26

### Added
- **Skill Graph Visualization** (`SkillGraph` class)
  - `to_ascii()`, `to_dot()`, `to_json()` output formats
- Full test suite (6 passing tests)
- Improved error handling in signature compatibility checks

### Changed
- Fixed critical bug in `perform_merge()` (merged skill was not being added back to registry)
- Enhanced semantic similarity integration
- Updated test descriptions for better merge triggering

## [0.2.0] - 2026-05-26

### Added
- Semantic merging using `sentence-transformers` (optional `[semantic]` extra)
- LangChain integration (`LangChainSkillGovernor`)
- CrewAI integration (`CrewAISkillGovernor`)

## [0.1.1] - 2026-05-26

### Added
- JSON persistence (`save()` / `load()`)
- Signature compatibility checks before merging
- Duplicate registration prevention
- `register_safe()` and `mark_safe_to_merge()` decorators

## [0.1.0] - 2026-05-26

### Added
- Initial release
- Core `SkillRegistry` with similarity-based merge suggestions
- Advanced merge engine with smart function wrapping
- CLI (`skill-gov`)
- Optional rapidfuzz acceleration (`[fuzzy]`)