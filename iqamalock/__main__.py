import sys


def main() -> int:
    if "--guard" in sys.argv:
        from .guard import run
        run()
        return 0
    from .app import run
    return run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
