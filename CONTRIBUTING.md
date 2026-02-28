# Contributing to USBIP Manager

Thank you for your interest in contributing!

## Getting Started

1. Fork the repository and clone your fork.
2. Create a virtual environment and install dependencies:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   pip install flake8 pytest
   ```
3. Make your changes on a feature branch:
   ```bash
   git checkout -b feature/my-improvement
   ```

## Code Style

- Follow PEP 8; max line length **120** characters.
- Run `flake8 src/` before committing.

## Running Tests

```bash
pytest tests/ -v
```

## Submitting a Pull Request

1. Ensure CI passes (lint + tests).
2. Fill out the pull request template.
3. Request a review.

## Reporting Issues

Use the GitHub issue tracker and choose the appropriate template (bug report or feature request).
