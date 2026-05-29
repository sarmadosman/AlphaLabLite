import argparse
import sys
import uuid
import json

import runners.executor as executor
import backend.db as db


def execute():
    script = sys.stdin.read()
    if script and not script.endswith("\n"):
        script += "\n"
    run_id = str(uuid.uuid4())

    database = db.Database()
    database.connect()

    try:
        database.add_run(run_id, script)
        results = executor.execute(script)

        for label, data in results.items():
            database.add_series(label, run_id, json.dumps(data))
        database.finish_run(run_id)

        print(f"Script successfully executed: {run_id}")

    except Exception as e:
        database.fail_run(run_id, str(e))
        print(f"Error occurred: {e}")


def view(run_id, items):
    database = db.Database()
    database.connect()

    for item in items:
        data = database.get_series(run_id, item)

        if data is None:
            print(f"{item}: not found")
            continue

        series = json.loads(data)

        print(f"{item}:")
        print(series)


def clear():
    database = db.Database()
    database.connect()
    database.clear()
    print("Database cleared")


def main():
    cli = argparse.ArgumentParser(
        prog="solution-cli",
        description="CLI tool"
    )

    commands = cli.add_subparsers(dest="command", required=True)

    commands.add_parser(
        "execute",
        help="Read entire stdin as input script"
    )

    commands.add_parser(
        "clear",
        help="Delete all saved runs and series"
    )

    view_cmd = commands.add_parser(
        "view",
        help="View items by ID"
    )
    view_cmd.add_argument("--id", required=True)
    view_cmd.add_argument("items", nargs="+")

    if len(sys.argv) == 1:
        cli.print_help()
        return

    args = cli.parse_args()

    if args.command == "execute":
        execute()
    elif args.command == "clear":
        clear()
    elif args.command == "view":
        view(args.id, args.items)


if __name__ == "__main__":
    main()
