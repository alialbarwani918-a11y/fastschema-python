# Contributing

Thanks for your interest in FastSchema. Contributions are welcome, especially improvements to correctness, performance, documentation, and test coverage.

## Before opening a pull request

1. Open an issue for significant behavior or API changes so the approach can be discussed.
2. Keep changes focused and add tests for behavior changes.
3. Run the test suite with `python -m unittest discover -s tests -v`.
4. Describe compatibility and performance implications in the pull request.

FastSchema currently implements only the JSON Schema subset listed in the README. Please update the supported-keyword documentation and tests when adding a keyword. Avoid adding runtime dependencies without prior discussion.
