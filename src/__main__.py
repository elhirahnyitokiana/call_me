#!/usr/bin/env python3
# ########################################################################### #
#   shebang: 1                                                                #
#                                                          :::      ::::::::  #
#   __main__.py                                          :+:      :+:    :+:  #
#                                                      +:+ +:+         +:+    #
#   By: eralaima <eralaima@student.42antananarivo.   +#+  +:+       +#+       #
#                                                  +#+#+#+#+#+   +#+          #
#   Created: 2026/11/18 08:45:46 by eralaima            #+#    #+#            #
#   Updated: 2026/12/03 11:43:39 by eralaima           ###   ########.fr      #
#                                                                             #
# ########################################################################### #

"""Run the function calling pipeline from the command line.

Load the function definitions and the user requests, then use
constrained decoding with a small language model to select a function
and generate its parameters for each request. Write the results to a
JSON output file.
"""


from argparse import ArgumentParser, Namespace
import sys
from .parser import ParseJson
from .mask import (
    built_table, generate_name, built_prompt,
    generate_param, built_string)
from pathlib import Path
from .models import Output
import json
from .banner import animate_banner
import typing
try:
    from pydantic import ValidationError
    from llm_sdk import Small_LLM_Model
except ModuleNotFoundError as e:
    print(f"Error: {e}")
    sys.exit(1)


top_line = f"\n{'═' * 150}\n"
bottom_line = f"\n{'~' * 150}\n"


def parse_arg(arg_to_read: list[str]) -> Namespace:
    """Parse the command-line arguments of the program.

    Read the paths of the function definitions file, of the input
    requests file and of the output file.

    Args:
        arg_to_read: Command-line arguments to parse, usually
            ``sys.argv[1:]``.

    Returns:
        A ``Namespace`` with the attributes ``functions_definition``,
        ``input`` and ``output``, each holding a path as a string.

    Raises:
        SystemExit: If an argument is invalid, or if ``--help`` is
            requested. This is the standard behavior of ``argparse``.
    """
    arg_parse = ArgumentParser(description="Functions calling loading...")
    arg_parse.add_argument(
        '--functions_definition',
        type=str,
        nargs="?",
        const="data/input/functions_definition.json",
        default="data/input/functions_definition.json",
        help="functions definition's path"
    )
    arg_parse.add_argument(
        '--input',
        type=str,
        nargs="?",
        const="data/input/function_calling_tests.json",
        default="data/input/function_calling_tests.json",
        help="functions calling test's path"
    )
    arg_parse.add_argument(
        '--output',
        type=str,
        nargs="?",
        const="data/output/function_calling_results.json",
        default="data/output/function_calling_results.json",
        help="functions calls's path"
    )
    return arg_parse.parse_args(arg_to_read)


def write_output(result: list[Output], path: str) -> None:
    """Write the generated results to a JSON file.

    Serialize each element of ``result`` and save the whole list in
    the file located at ``path``.

    Args:
        result: Results to write, one per processed request.
        path: Path of the output file.

    Raises:
        OSError: If the output file cannot be written.
    """
    output_list = [output.model_dump() for output in result]
    try:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as file:
            json.dump(output_list, file, indent=2, ensure_ascii=False)
    except OSError as e:
        raise Exception(e)


if __name__ == "__main__":
    try:
        ids_nb = {}
        arg_parse = parse_arg(sys.argv[1:])
        parse_json = ParseJson()
        result = []
        functions = parse_json.load_file(arg_parse.functions_definition)
        if not functions:
            raise Exception("Missing of functions definition")
        parse_json.parse_f_definition(functions)
        prompts = parse_json.load_file(arg_parse.input)
        if not prompts:
            raise Exception("No prompt detected")
        parse_json.parse_prompt(prompts)
        llm = Small_LLM_Model()
        table = built_table(llm, parse_json._functions_name)
        max_step = 30
        for c in "0123456789.-":
            ids = llm.encode(c).tolist()[0]
            if len(ids) != 1:
                raise Exception("Invalid parameter")
            ids_nb[ids[0]] = c
        ids_quote = llm.encode('"').tolist()[0]
        ids_comma = llm.encode(",").tolist()[0]
        ids_accolade = llm.encode("}").tolist()[0]
        string, candidate_str, ids_end, length = built_string(
            llm, ids_quote[0])
        with open("src/banner.txt", "r") as b:
            banner: typing.Any = b.read()
            animate_banner(banner)
        for i, request in enumerate(parse_json._prompt):
            try:
                print(top_line)
                print("\t", end="")
                print(f"{'PROMPT': <12}{request.prompt}")
                text = built_prompt(
                    parse_json._functions_name, request.prompt)
                prompt_id = llm.encode(text).tolist()[0]
                name_decoded = generate_name(
                    llm, prompt_id, table, ids_quote[0], max_step)
                print("\t", end="")
                print(f"{'NAME': <12}{name_decoded}")
                param = generate_param(
                    llm, parse_json._functions_name[name_decoded],
                    prompt_id + table[name_decoded], ids_nb, ids_comma[0],
                    ids_accolade[0], ids_end,
                    candidate_str, string, max_step)
                print("\t", end="")
                print(f"{'PARAMETERS': <12}{param}")
                output = Output(
                    prompt=request.prompt,
                    name=name_decoded,
                    parameters=param)
                result.append(output)
                print(bottom_line)
            except Exception as e:
                sys.stderr.write(
                    f"Error in prompt {i}, ignored ({request.prompt}): {e}")
        write_output(result, arg_parse.output)
    except (Exception, ValidationError) as e:
        print(f"Error: {e}")
        sys.exit(1)
    except BaseException:
        with open("src/goodbye.txt", "r") as g:
            goodbye: typing.Any = g.read()
            sys.stdout.write(goodbye)
        sys.stdout.flush()
