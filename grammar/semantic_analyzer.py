from typing import Any, Dict, List


class SemanticError(Exception):
    pass

# accepted transformations and their signatures
# SERIES are a numeric timeseries
# BOOLEAN_SERIES are a {0.0, 1.0}-valued output (example from CrossAbove)
# PortfolioSimulation enforces distinction -> entry/exit must be signals and not just raw price series
SIGNATURES = {
    "Fetch": {
        "inputs": [],
        "configs": ["ID"],
        "output": "SERIES",
    },
    "SimpleMovingAverage": {
        "inputs": ["SERIES"],
        "configs": ["NUMBER"],
        "output": "SERIES",
    },
    "ExponentialMovingAverage": {
        "inputs": ["SERIES"],
        "configs": ["NUMBER"],
        "output": "SERIES",
    },
    "RateOfChange": {
        "inputs": ["SERIES"],
        "configs": ["NUMBER"],
        "output": "SERIES",
    },
    "CrossAbove": {
        "inputs": ["SERIES", "SERIES"],
        "configs": [],
        "output": "BOOLEAN_SERIES",
    },
    "ConstantSeries": {
        "inputs": ["SERIES"],
        "configs": ["NUMBER"],
        "output": "SERIES",
    },
    "PortfolioSimulation": {
        "inputs": ["BOOLEAN_SERIES", "BOOLEAN_SERIES", "SERIES"],
        "configs": ["NUMBER"],
        "output": "SERIES",
    },
}

def analyze(program: List[Dict[str, Any]]):
    symbols: Dict[str, str] = {}

    for statement in program:
        analyze_statement(statement, symbols)

    return symbols


def analyze_statement(statement: Dict[str, Any], symbols: Dict[str, str]):
    output = statement["output"]
    function = statement["function"]

    if output in symbols:
        raise SemanticError(f"Series {output!r} is already defined")

    signature = transformation_signature(function)
    validate_configs(function, statement["configs"], signature["configs"])
    validate_inputs(function, statement["inputs"], signature["inputs"], symbols)

    symbols[output] = signature["output"]


def transformation_signature(function: str) -> Dict[str, Any]:
    if function not in SIGNATURES:
        raise SemanticError(f"Unknown transformation {function!r}")
    return SIGNATURES[function]


def validate_configs(function: str, configs: List[str], expected_types: List[str]) -> None:
    if len(configs) != len(expected_types):
        raise SemanticError(
            f"{function} expects {len(expected_types)} configs, got {len(configs)}"
        )

    for index, (config, expected_type) in enumerate(zip(configs, expected_types), start=1):
        actual_type = config_type(config)
        try:
            require_type(expected_type, actual_type, f"config {index} to {function}")
        except SemanticError as error:
            raise SemanticError(f"{error}; value {config!r}") from error


def validate_inputs(function: str, inputs: List[str], expected_types: List[str], symbols: Dict[str, str]):
    if len(inputs) != len(expected_types):
        raise SemanticError(
            f"{function} expects {len(expected_types)} input series, got {len(inputs)}"
        )

    for index, (input_name, expected_type) in enumerate(zip(inputs, expected_types), start=1):
        actual_type = series_type(input_name, symbols)
        try:
            require_type(expected_type, actual_type, f"input {index} to {function}")
        except SemanticError as error:
            raise SemanticError(f"{error}; series {input_name!r}") from error


def series_type(name: str, symbols: Dict[str, str]) -> str:
    if name not in symbols:
        raise SemanticError(f"Undefined input series {name!r}")
    return symbols[name]


def config_type(value: str) -> str:
    try:
        float(value)
    except ValueError:
        return "ID"
    return "NUMBER"


def require_type(expected_type: str, actual_type: str, context: str) -> None:
    if expected_type != actual_type:
        raise SemanticError(f"{context} must be {expected_type}, got {actual_type}")
