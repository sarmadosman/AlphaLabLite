import sys

import interfaces.api as api
import interfaces.cli as cli


def main():
    # pass "api" as the first argument to start the REST server 
    # otherwise, CLI used by default
    if len(sys.argv) > 1 and sys.argv[1] == "api":
        sys.argv.pop(1)
        api.main()
        return

    cli.main()


if __name__ == "__main__":
    main()
