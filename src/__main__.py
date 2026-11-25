#!/usr/bin/env python3
# ########################################################################### #
#   shebang: 1                                                                #
#                                                          :::      ::::::::  #
#   __main__.py                                          :+:      :+:    :+:  #
#                                                      +:+ +:+         +:+    #
#   By: eralaima <eralaima@student.42antananarivo.   +#+  +:+       +#+       #
#                                                  +#+#+#+#+#+   +#+          #
#   Created: 2026/11/18 08:45:46 by eralaima            #+#    #+#            #
#   Updated: 2026/11/25 15:35:56 by eralaima           ###   ########.fr      #
#                                                                             #
# ########################################################################### #

from argparse import ArgumentParser, Namespace
import sys
from pydantic import ValidationError, BaseModel
from .parser import ParseJson
from .mask import (
    built_table, generate_name, built_prompt,
    generate_param, built_string)
from llm_sdk import Small_LLM_Model
from pathlib import Path
import json
from .banner import animate_banner


BANNER = "\n".join([
    (
        r" ██████╗     ██████╗     ██╗         ██╗            "
        r"███╗   ███╗    ███████╗       "
        r"███╗   ███╗    ██████╗     ██╗   ██╗    ██████╗     ███████╗   "
    ),
    (
        r"██╔════╝    ██╔═══██╗    ██║         ██║            "
        r"████╗ ████║    ██╔════╝       "
        r"████╗ ████║    ██╔═══██╗    ╚██╗ ██╔╝    ██╔══██╗    ██╔════╝   "
    ),
    (
        r"██║         ████████║    ██║         ██║            "
        r"██╔████╔██║    █████╗         "
        r"██╔████╔██║    ████████║     ╚████╔╝     ██████╔╝    █████╗     "
    ),
    (
        r"██║         ██╔═══██║    ██║         ██║            "
        r"██║╚██╔╝██║    ██╔══╝         "
        r"██║╚██╔╝██║    ██╔═══██║      ╚██╔╝      ██╔══██╗    ██╔══╝     "
    ),
    (
        r"╚██████╗    ██║   ██║    ███████╗    ███████╗       "
        r"██║ ╚═╝ ██║    ███████╗       "
        r"██║ ╚═╝ ██║    ██║   ██║       ██║       ██████╔╝    ███████╗   "
    ),
    (
        r" ╚═════╝    ╚═╝   ╚═╝    ╚══════╝    ╚══════╝       "
        r"╚═╝     ╚═╝    ╚══════╝       "
        r"╚═╝     ╚═╝    ╚═╝   ╚═╝       ╚═╝       ╚═════╝     ╚══════╝   "
    ),
])


GOODBYE_BANNER = "\n".join([
    (
        r"  ██████╗  ██████╗  ██████╗  ██████╗  "
        r"██████╗  ██╗   ██╗ ███████╗"
    ),
    (
        r" ██╔════╝ ██╔═══██╗██╔═══██╗ ██╔══██╗ "
        r"██╔══██╗ ╚██╗ ██╔╝ ██╔════╝"
    ),
    (
        r" ██║  ███╗██║   ██║██║   ██║ ██║  ██║ "
        r"██████╔╝  ╚████╔╝  █████╗  "
    ),
    (
        r" ██║   ██║██║   ██║██║   ██║ ██║  ██║ "
        r"██╔══██╗   ╚██╔╝   ██╔══╝  "
    ),
    (
        r" ╚██████╔╝╚██████╔╝╚██████╔╝ ██████╔╝ "
        r"██████╔╝    ██║    ███████╗"
    ),
    (
        r"  ╚═════╝  ╚═════╝  ╚═════╝  ╚═════╝  "
        r"╚═════╝     ╚═╝    ╚══════╝"
    ),
])

CLEAR_SCREEN = "\033[2J\033[H"
SHOW_CURSOR = "\033[?25h"
CYAN_BOLD = "\033[1;96m"
RESET = "\033[0m"


class Output(BaseModel):
    prompt: str
    name: str
    parameters: dict[str, float | str]


def parse_arg(arg_to_read: list[str]) -> Namespace:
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
        const="data/output/function_calls.json",
        default="data/output/function_calls.json",
        help="functions calls's path"
    )
    return arg_parse.parse_args(arg_to_read)


def write_output(result: list[Output], path: str) -> None:
    output_list = [output.model_dump() for output in result]
    try:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as file:
            json.dump(output_list, file, indent=2)
        animate_banner(BANNER)
    except OSError as e:
        raise Exception(e)


if __name__ == "__main__":
    try:
        ids_nb = {}
        arg_parse = parse_arg(sys.argv[1:])
        parse_json = ParseJson()
        result = []
        functions = parse_json.load_file(arg_parse.functions_definition)
        parse_json.parse_f_definition(functions)
        prompts = parse_json.load_file(arg_parse.input)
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
        for i, request in enumerate(parse_json._prompt):
            try:
                text = built_prompt(parse_json._functions_name, request.prompt)
                prompt_id = llm.encode(text).tolist()[0]
                name_decoded = generate_name(
                    llm, prompt_id, table, ids_quote[0], max_step)
                param = generate_param(
                    llm, parse_json._functions_name[name_decoded],
                    prompt_id + table[name_decoded], ids_nb, ids_comma[0],
                    ids_accolade[0], ids_end, candidate_str, string, max_step)
                output = Output(
                    prompt=request.prompt,
                    name=name_decoded,
                    parameters=param)
                result.append(output)
            except Exception as e:
                sys.stderr.write(
                    f"Error in prompt {i}, ignored ({request.prompt}): {e}")
        write_output(result, arg_parse.output)
    except (Exception, ValidationError) as e:
        print(f"Error: {e}")
        sys.exit(1)
    except BaseException:
        sys.stdout.write(
            f"{CLEAR_SCREEN}{SHOW_CURSOR}"
            f"{CYAN_BOLD}{GOODBYE_BANNER}{RESET}\n"
        )
        sys.stdout.flush()
