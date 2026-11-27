#!/usr/bin/env python3
# ########################################################################### #
#   shebang: 1                                                                #
#                                                          :::      ::::::::  #
#   parser.py                                            :+:      :+:    :+:  #
#                                                      +:+ +:+         +:+    #
#   By: eralaima <eralaima@student.42antananarivo.   +#+  +:+       +#+       #
#                                                  +#+#+#+#+#+   +#+          #
#   Created: 2026/11/18 08:45:46 by eralaima            #+#    #+#            #
#   Updated: 2026/11/27 14:53:48 by eralaima           ###   ########.fr      #
#                                                                             #
# ########################################################################### #

import json
from typing import Any
from .models import FunctionCalling, FunctionDefinition


class ParseJson:
    def __init__(self) -> None:
        self._functions_name: dict[str, FunctionDefinition] = {}
        self._prompt: list[FunctionCalling] = []

    @staticmethod
    def load_file(file_name: str) -> Any:
        with open(file_name, "r") as file:
            content: Any = json.load(file)
        return content

    def parse_f_definition(self, content: Any) -> None:
        for function in content:
            try:
                if function.keys() not in ["name", "description", "parameters", "returns"]:
                    raise Exception("Unknown key")
                definition = FunctionDefinition(
                    name=function['name'],
                    description=function['description'],
                    parameters=function['parameters'],
                    returns=function['returns'])
                self._functions_name[function['name']] = definition
            except KeyError as e:
                raise Exception(f"Missing of key {e}")

    def parse_prompt(self, content: Any) -> None:
        for prompt in content:
            if prompt.keys() != "prompt":
                raise Exception("Unknown key")
            calling = FunctionCalling(prompt=prompt['prompt'])
            self._prompt.append(calling)
