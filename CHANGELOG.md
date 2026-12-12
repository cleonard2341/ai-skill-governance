# Changelog

All notable changes to AI Skill Governance will be documented in this file.

## [0.3.1] - 2026-12-12

### Fixed
- Auto-merge now compares skill name and description, stores the merged `Skill`, and records a string name in history
- `MergeEngine.merge()`, `SkillRegistry.perform_merge()`, and `register_safe()` accept `force=True`, matching their error messages
- `skill-gov status` and `skill-gov merge` load and save a real registry file instead of a hardcoded demo
- Click is a core dependency so `skill-gov` imports on a standard install
- LangChain `get_tools()` returns the registry's current tools after a merge
- Merged wrappers log secondary failures and propagate primary exceptions instead of swallowing them
- `load()` restores saved skill metadata

### Removed
- Personal donation-account links from the README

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