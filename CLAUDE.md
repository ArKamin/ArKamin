# CLAUDE.md

Guidance for Claude Code (and other AI assistants) working in this repository.

## Repository status

This repository is currently **empty** — no source code, build configuration, or
commit history exists yet. Treat it as a greenfield project. When the first code
lands, update this file in the same change so the sections below reflect reality
instead of placeholders.

- Remote: `arkamin/arkamin` on GitHub
- Default development branch (this task): `claude/add-claude-documentation-xXd9S`
- Default base branch (once seeded): `main`

## How to update this file

Whenever a change introduces or substantially alters any of the following,
update the relevant section here in the same PR:

- Languages, frameworks, or runtime versions
- Build / test / lint commands
- Top-level directory layout
- Coding conventions, formatters, or commit-message style
- Required environment variables or external services
- Release / deployment workflow

Keep it short. Prefer concrete commands and file paths over prose.

## Codebase structure

_To be filled in once the project is seeded._ Suggested skeleton when you
populate it:

```
<root>
├── src/             # application code
├── tests/           # automated tests
├── scripts/         # developer / CI scripts
├── docs/            # additional documentation
└── <build config>   # e.g. package.json, pyproject.toml, Cargo.toml, go.mod
```

When code is added, replace the tree above with the actual layout and a
one-line description of each top-level entry.

## Development workflow

Until tooling is chosen, there are no canonical commands. Once the project is
initialized, document the real commands here, for example:

```
# Install dependencies
<package-manager> install

# Run the app locally
<run command>

# Run tests
<test command>

# Lint / format
<lint command>
<format command>

# Type check (if applicable)
<typecheck command>
```

Prefer commands that work from a clean checkout with no manual setup beyond
installing dependencies.

## Conventions

Adopt these defaults unless the project decides otherwise:

- **Branches**: feature work on `claude/<short-description>-<suffix>` or
  `feature/<short-description>`; bug fixes on `fix/<short-description>`.
- **Commits**: short imperative subject (≤72 chars). Body explains *why*, not
  *what*. One logical change per commit.
- **Pull requests**: open as **draft** first; include a Summary and Test plan
  section. Keep PRs focused — split unrelated changes.
- **Code style**: rely on a formatter (e.g. Prettier, Black, gofmt, rustfmt)
  rather than hand-formatting. Wire it into CI once chosen.
- **Tests**: add or update tests alongside behavior changes. New modules ship
  with at least one happy-path test.
- **Secrets**: never commit credentials, tokens, or `.env` files. Use
  `.env.example` for documenting required variables.

## Working with this repo as Claude

- Develop on the branch named in the task instructions
  (`claude/add-claude-documentation-xXd9S` for the current task). Do not push
  to `main` directly.
- Push with `git push -u origin <branch>`. After pushing, open a **draft** PR
  if one does not already exist.
- GitHub interactions go through the `mcp__github__*` MCP tools. The `gh` CLI
  is not available in this environment.
- MCP tool access is restricted to `arkamin/arkamin`. Do not attempt to
  read from or write to other repositories.
- Prefer editing existing files over creating new ones; do not create
  documentation files unless explicitly requested.
- Match the scope of changes to what was requested — no opportunistic
  refactors, dependency bumps, or formatting sweeps in unrelated files.

## Things to verify before marking work complete

- [ ] Code compiles / type-checks (when tooling exists)
- [ ] Tests pass locally (when tests exist)
- [ ] Lint / format clean
- [ ] No secrets, large binaries, or generated artifacts committed
- [ ] CLAUDE.md updated if any section above is now stale
- [ ] PR opened as draft with a clear summary and test plan
