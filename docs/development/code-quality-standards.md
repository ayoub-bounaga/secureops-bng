# Code Quality Standards

## 1. General Principles

- Write clean, readable, and maintainable code.
- Follow consistent naming conventions.
- Avoid duplicated code.
- Keep functions and classes focused on one responsibility.
- Handle errors explicitly.
- Never commit secrets, credentials, or sensitive data.

## 2. Java Standards

- Java 21 is the target version.
- Follow standard Java naming conventions.
- Use meaningful class, method, and variable names.
- Keep classes focused on a single responsibility.
- Apply consistent formatting.
- Write unit tests for business logic.
- Avoid unused imports and unnecessary dependencies.

## 3. Frontend Standards

- Use TypeScript for frontend development.
- Follow ESLint rules.
- Use Prettier for formatting.
- Prefer reusable React components.
- Use meaningful component and variable names.
- Avoid duplicated UI logic.

## 4. Code Formatting

- EditorConfig defines common editor settings.
- Prettier defines frontend formatting.
- Use UTF-8 encoding.
- Use LF line endings by default.
- Remove trailing whitespace.

## 5. Conventional Commits

Commit messages must follow:

<type>(<scope>): <description>

Allowed types:

- feat: New feature
- fix: Bug fix
- docs: Documentation changes
- style: Formatting changes
- refactor: Code restructuring
- test: Tests
- chore: Maintenance tasks
- ci: CI/CD changes
- build: Build system changes

Examples:

- feat(identity): implement authentication
- fix(scanner): handle polling timeout
- docs(architecture): update system diagram
- chore(build): configure code formatting

## 6. Pull Request Rules

- All changes must be submitted through Pull Requests.
- No direct commits to main or develop.
- Pull Requests must have a clear description.
- Changes must be reviewed before merging.
- CI checks must pass before merging.
- Security-sensitive changes require additional review.

## 7. Security Requirements

- Never hardcode secrets.
- Never commit API keys, tokens, or passwords.
- Validate external input.
- Follow least-privilege principles.
- Keep dependencies updated.