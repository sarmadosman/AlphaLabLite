# AlphaLabLite

AlphaLabLite is a Python project that simulates a small time-series analysis engine. 

The application includes a custom scripting language, a lexer, a parser, a semantic analyzer, an execution engine, a SQLite database layer, a command-line interface, and a simple REST API. 


A user can write a smallscript describing financial/time-series transformations, run it, and then view
the generated output series later.

## Features
- A custom lexer that breaks input scripts into tokens
- A table-driven parser that validates the script grammar
- An AST builder that converts valid scripts into structured data
- A semantic analyzer that checks transformation names, input counts, and types
- An execution engine that runs transformations in order
- A SQLite database used to save runs and output series
- A CLI for executing scripts and viewing results
- A REST API for running the same engine through HTTP requests
- Built-in time-series transformations

## Project Structure
```text
AlphaLabLite/
  main.py                         Entry point for CLI or API mode
  interfaces/
    cli.py                        Command-line interface
    api.py                        REST API server
  language/
    lexer.py                      Converts scripts into tokens
    parser.py                     Parses tokens into an AST
    semantic_analyzer.py          Validates transformation names, inputs, and types
  runner/
    executor.py                   Runs validated scripts
    transformations.py            Transformation implementations
  backend/
    db.py                         SQLite database layer
```

## Requirements

- Python 3
- No external Python packages are required

The project only uses Python's standard library.

## How the Project Works

At a high level, AlphaLabLite runs scripts through several stages:

1. The lexer reads the script and converts it into tokens.
2. The parser checks whether the tokens follow the grammar.
3. The AST builder converts the script into a list of statements.
4. The semantic analyzer checks whether each transformation is valid.
5. The executor runs each transformation in order.
6. The results are stored in SQLite using a generated run ID.
7. The user can view saved output series through the CLI or REST API.

Each file has a certain fuctionality, so the lexer, parser, analyzer, executor, API, CLI, and database code are split, ensuring separtation of concerns.

## CLI

Run commands from the project root directory.

### Executing a Script

```bash
python3 AlphaLabLite/main.py execute\n
[SEQUENCE OF ASSIGNMENTS AND FUNCTION CALLS]\n
^D
```

If the script runs successfully, the CLI prints a run ID:

```text
Script successfully executed: <run_id>
```

### View Results

Use the run ID returned by the `execute` command as input for view command:

```bash
python3 AlphaLabLite/main.py view --id <run_id> [DESIRED OUTPUTS]
```

### Clear the Database

```bash
python3 AlphaLabLite/main.py clear
```

This deletes all saved runs and output series from the SQLite database.

## Running the REST API

Start the API server on one terminal:

```bash
python3 AlphaLabLite/main.py api
```

The server runs at local:

```text
http://127.0.0.1:8000
```

## API Usage

### Execute a Script

In a seperate terminal:

```bash
curl -X POST http://127.0.0.1:8000/execute \
  -H "Content-Type: application/json" \
  -d '{"script":"price = Fetch{OneMinuteGoldPrices}{}\nsma = SimpleMovingAverage{5}{price}\n"}'
```
(MAKE SURE TO USE '' AND NOT ’’ TO AVOID PARSING ERRORS)

Example response:

```json
{
  "message": "Script successfully executed",
  "result": "<run_id>"
}
```

### View Output Series

```bash
curl "http://127.0.0.1:8000/view/<run_id>?items=price&items=sma"
```

Example response:

```json
{
  "price": [1799.5677, 1803.2708],
  "sma": [null, null]
}
```

## Script Syntax

Each statement uses this format:

```text
output = Transformation{configs}{inputs}
```

Each statement must be on its own line.

Example script:

```text
price = Fetch{OneMinuteGoldPrices}{}
sma = SimpleMovingAverage{5}{price}
ema = ExponentialMovingAverage{0.2}{price}
roc = RateOfChange{3}{price}
threshold = ConstantSeries{1800}{price}
entry = CrossAbove{price,threshold}
exit = CrossAbove{threshold,price}
portfolio = PortfolioSimulation{10000}{entry,exit,price}
```

## Available Transformations

| Transformation | Configs | Inputs | Output |
| --- | --- | --- | --- |
| `Fetch` | data source name | none | numeric series |
| `SimpleMovingAverage` | window size | 1 numeric series | numeric series |
| `ExponentialMovingAverage` | alpha | 1 numeric series | numeric series |
| `RateOfChange` | period | 1 numeric series | numeric series |
| `CrossAbove` | none | 2 numeric series | boolean series |
| `ConstantSeries` | constant value | 1 numeric series | numeric series |
| `PortfolioSimulation` | starting balance | entry signal, exit signal, price series | numeric series |

## Available Data Sources

The `Fetch` transformation reads from `fetch_transformation_data.csv`.

## Validation Rules

- Series must be defined before they are used.
- Output names cannot be reused in the same script.
- Transformation names must match one of the supported transformations.
- Config values must match the expected type for the transformation.
- `PortfolioSimulation` expects entry and exit inputs to be boolean series,
  usually produced by `CrossAbove`.

These rules are checked before execution so that many script errors can be
caught early instead of failing later inside the transformation functions.

## Database

AlphaLabLite stores execution results in `alphalab_lite.db`.

The database tables are created automatically:

- `runs`: stores run IDs, scripts, statuses, and error messages
- `series`: stores output series for each run

## Error Handling

If a script fails during parsing, semantic validation, or execution, the run is
marked as failed in the database and the error message is returned through the
CLI or API.
