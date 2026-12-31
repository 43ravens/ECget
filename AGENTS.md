# AGENTS Instructions

## Project & Environment Overview
- **Repository:** Origin repository is on GitHub (`https://github.com/43ravens/ECget`).
- **Application:** Tool to get observation data from Environment & Climate Change Canada web services and sites and store it in project-specific file formats.
- **Package Manager:** This project uses [mamba](https://mamba.readthedocs.io/en/latest/) for environment and dependency.
- **Python Version:** Python 3.15.
- **GitHub CLI:** The GitHub CLI (`gh`) tool is included in the `ecget` environment for use by agents.

## Execution Rules (Crucial)
1. **Never use raw global tools:** Do NOT execute direct `pip install`, `python`, `pytest`.
2. **Always use Mamba:**
   - Run Python scripts: `$HOME/miniforge3/envs/ecget/bin/python <script.py>`
   - Add new dependencies: `$HOME/miniforge3/condabin/mamba <package_name>`
   - Run test suite: `$HOME/miniforge3/envs/ecget/bin/pytest` (extra arguments can be appended, e.g. `tests/views/test_figures.py` for single-file debugging).
   - Build documentation: `(cd docs && make clean html)`
   - Check documentation links: `(cd docs && make linkcheck)`
   - Run GitHub CLI commands: `$HOME/miniforge3/envs/ecget/bin/gh <command>`

## Directory Layout
- `ecget/`: Core application source code.
- `docs/`: Sphinx documentation (`index.rst`, `conf.py`, `Makefile`).
- `tests/`: Pytest unit test suite mirroring `ecget/`.
- `.github/`: GitHub Actions CI/CD workflows (`workflows/`) and Dependabot configuration.

### Unit Tests
For new and updated tests:
1. **Pytest Fixtures over Mocks**: Prefer `monkeypatch` and `tmp_path` fixtures over `unittest.mock.patch`
   decorators or context managers.
2. **Real File Operations in Tests**: Use `tmp_path` and real file creation/inspection instead of mocking
   `pathlib.Path.exists` and `pathlib.Path.open`.
3. **Autouse Fixtures**: Consolidate repetitive monkeypatching across test classes into class-level
   `@staticmethod` autouse fixtures.
4. **Callable Stubs**: Prefer named local `def` functions (not `lambda` expressions or
   `unittest.mock.Mock` instances) for `monkeypatch.setattr()` and simple return-value stubs.
It is sufficient to run the test suite in the `ecget` environment. Do not run `tox`.

## Git Commits and Remote Actions
- **Committing:** Agents may commit changes automatically on their working branch once formatting checks and tests pass.
- **Documentation checks:** When changing files under `docs/` or public Python docstrings, run both `pixi run -e docs docs` and `pixi run -e docs linkcheck` before committing or opening a pull request.
- **Confirmation required:** Wait for explicit user confirmation before pushing branches, opening a pull request, or deleting a worktree/branch.
- **Commit message format:**
  - Start with an imperative sentence (≤50 characters, no period).
  - Leave a blank line.
  - Follow with a detailed explanation of 2–3 sentences maximum, or a bullet list of up to 7 items.
  - Avoid overly verbose descriptions or unnecessary details.

## Git Worktree Workflow
Always work on a descriptively named branch, rather than working directly on `main`.
For non-trivial changes (new features, bug fixes, complex refactors):
1. Create a new Git worktree inside `.worktrees/` at the project root, rather than working directly in the main checkout.
2. Name the branch descriptively (e.g., `feature/auth-refactor`, `fix/data-loading`).
3. After creating the worktree, run `pixi install -e dev` inside it to set up the local environment.
4. Run all tests and builds inside the worktree environment.
5. When merging a PR from a worktree with `gh pr merge`, omit `--delete-branch` (since `main` is already checked out in the root repo).
6. Once merged or completed, clean up from the repo root: remove the worktree with `git worktree remove .worktrees/<name>`, delete the local branch (`git branch -D <branch>` after a squash-merge), and fast-forward `main` with `git pull --ff-only`.

## Safety & Constraints
- **Environment Isolation:** Do not suggest creating global virtual environments (`venv` or `virtualenv`).
- **Version Management:** `ecget/__pkg_metadata__.py` is manually edited during releases (and should not be edited during regular feature/bugfix work).
