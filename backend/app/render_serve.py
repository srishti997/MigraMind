"""Fail-closed placeholder for an unreviewed hosted entry point.

No app, configuration or database is imported while the provider trust boundary
and synthetic sandbox are unverified. This module intentionally binds no socket.
"""


def main():
    raise SystemExit('Hosted demo startup is disabled pending security and PostgreSQL validation.')


if __name__ == '__main__':
    main()
