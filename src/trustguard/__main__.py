"""Minimal entry point: verifies that the package can run."""
from trustguard import MILESTONE, PROJECT_NAME, __version__


def main() -> None:
    print(f"{PROJECT_NAME} | {MILESTONE} | v{__version__}")
    print("[OK] Package initialized. No AEB or IA implemented yet.")


if __name__ == "__main__":
    main()
