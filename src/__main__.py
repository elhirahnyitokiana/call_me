#!/usr/bin/env python3
# ########################################################################### #
#   shebang: 1                                                                #
#                                                          :::      ::::::::  #
#   __main__.py                                          :+:      :+:    :+:  #
#                                                      +:+ +:+         +:+    #
#   By: eralaima <eralaima@student.42antananarivo.   +#+  +:+       +#+       #
#                                                  +#+#+#+#+#+   +#+          #
#   Created: 2026/11/18 08:45:46 by eralaima            #+#    #+#            #
#   Updated: 2026/11/24 10:32:09 by eralaima           ###   ########.fr      #
#                                                                             #
# ########################################################################### #

from argparse import ArgumentParser, Namespace
import sys
from pydantic import ValidationError
from .parser import ParseJson
from .mask import built_table, generate, built_prompt
from llm_sdk import Small_LLM_Model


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

if __name__ == "__main__":
    # try:
    arg_parse = parse_arg(sys.argv[1:])
    parse_json = ParseJson()
    functions = parse_json.load_file(arg_parse.functions_definition)
    parse_json.parse_f_definition(functions)
    prompts = parse_json.load_file(arg_parse.input)
    parse_json.parse_prompt(prompts)
    llm = Small_LLM_Model()
    end_id = llm.encode('"').tolist()[0]
    table = built_table(llm, parse_json._functions_name)
    for request in parse_json._prompt:
        text = built_prompt(parse_json._functions_name, request.prompt)
        prompt_id = llm.encode(text).tolist()[0]
        name_decoded = generate_name(llm, prompt_id, table, end_id[0], 30)
        print(name_decoded)
    # except (BaseException, ValidationError) as e:
        # print(f"Error: {e}")
        # sys.exit(1)
