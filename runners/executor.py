# shared transformation executor used by CLI and REST API

import grammar.lexer as lexer, grammar.parser as parser, grammar.semantic_analyzer as semantic_analyzer
import runners.transformations as transformations


def execute(script):
   # checks syntax and semantics and runs the generated AST,
   # returns all output series with name.
    tokens = lexer.tokenize(script)
    ast = parser.build_ast(tokens)
    semantic_analyzer.analyze(ast)
    return run_ast(ast)


def run_ast(ast):
    results = {}  # symbol table: maps each output name to its computed series
    for statement in ast:
        output = statement["output"]
        function = statement["function"]
        configs = statement["configs"]
        inputs = statement["inputs"]

        input_series = [results[name] for name in inputs]
        results[output] = run_transformation(function, configs, input_series)

    return results


def run_transformation(function, configs, input_series):
    if function == "Fetch":
        return transformations.fetch_transformation(configs[0])
    elif function == "ExponentialMovingAverage":
        return transformations.exponential_moving_average(float(configs[0]), input_series[0])
    elif function == "SimpleMovingAverage":
        return transformations.simple_moving_average(int(configs[0]), input_series[0])
    elif function == "RateOfChange":
        return transformations.rate_of_change(int(configs[0]), input_series[0])
    elif function == "CrossAbove":
        return transformations.cross_above(input_series[0], input_series[1])
    elif function == "ConstantSeries":
        return transformations.constant_series(float(configs[0]), input_series[0])
    elif function == "PortfolioSimulation":
        # script input order is (entry, exit, price), but the function signature is (balance, price, entry, exit)
        return transformations.portfolio_simulation(float(configs[0]), input_series[2], input_series[0], input_series[1])
    else:
        raise ValueError(f"Unknown transformation: {function!r}")
