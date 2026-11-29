# Telegram button menu - Development Guidelines

This file provides guidance to vibe code in this repository.

# Project 

The goal of this project is a small python package to allow the simple creation 
of complex button menues for a telegram chat bot application. Menues should 
be desiged by a single structures file. 

The package relies on the python package "python-telegram-bot".

## Communication style
- Write in clear conversational English.
- Use simple language whenever possible
- Avoid buzz words, cooperate jargon and vague statements
- Focus on practival examples and actionable insights
- Prioritize clarity over sophistication

## Project Structure
- Use `src/` layout for the main package
- Place tests in `tests/` directory
- Use `pyproject.toml` for project configuration (modern standard)
- Include `README.md` at root with project description, installation, and usage
- Document API in `docs/` or module docstrings

## Code Style
- Follow PEP 8 style guide
- Use type hints (PEP 484) for public APIs
- Limit line length to 88 characters
- Use double quotes for strings
- Import ordering: standard library, third-party, local (one blank line between groups)

## Developemnt rules
- Always ask clarifying questions before starting a complex task.
- Always present a plan before execution
- Never make assumptions when imporant information are missing.
- Keep outputs concise and relevant.
- Do not include filler content to increase length.
- Use practical examples whenever possible
- When multiple approaches are possible, exmplain the tradeoffs.
- If uncertain, ask before proceeding.
- Review outputs before final delivery.

## Agent behaviour
Before starting with any task:
1) Understand the objective or clarifying
2) Ask clarifying questions if needed
3) Create a plan
4) Present the plan and allow a Review
5) Execute the plan step by step. Use sub-agents if appropriate
6) Review the outputs
7) Improve weak areas
8) Deliver the final result

## Testing
- Use `pytest` for test framework
- Place test files parallel to source: `tests/` mirrors `src/`
- Test files named `test_*.py` or `*_test.py`
- Aim for 80%+ test coverage
- Include both unit and integration tests
- Use fixtures for test dependencies

## Dependencies
- Specify runtime dependencies in `pyproject.toml` under `[project.dependencies]`
- Development dependencies under `[project.optional-dependencies]` with `dev` group
- Use `uv` for package management and for all executions `uv run`
- Pin major versions in dependencies where stability matters

## Version Control
- Use semantic versioning (SemVer)
- Write atomic commits with clear messages
- Use Conventional Commits format: `feat:`, `fix:`, `docs:`, `refactor:`, etc.
- Include tests with feature commits

## Documentation
- Use Google-style docstrings for public APIs
- Include module-level docstrings in all source files
- Document return types and exceptions raised
- Keep README updated with project status and examples

## CI/CD
- GitHub Actions or GitLab CI for automation
- Run tests on push and pull requests
- Check code formatting with `black`
- Run type checking with `mypy`
- Build and publish packages automatically on version tags

## Development Tools
- Formatting: `ruff format` or `black`
- Linting: `ruff check`
- Type checking: `mypy --strict`
- Import sorting: `ruff check --select I`
- Pre-commit hooks recommended for automation

## File Naming
- Use lowercase with underscores for Python files: `my_module.py`
- Use lowercase with hyphens for directories: `my-package/`
- Avoid spaces in paths

## Workflow
- Create feature branches from `main`
- Merge via pull requests with at least one approval
- Protected `main` branch
- Squash merge for clean history
