#!/usr/bin/env python3
# ########################################################################### #
#   shebang: 1                                                                #
#                                                          :::      ::::::::  #
#   parser.py                                            :+:      :+:    :+:  #
#                                                      +:+ +:+         +:+    #
#   By: eralaima <eralaima@student.42antananarivo.   +#+  +:+       +#+       #
#                                                  +#+#+#+#+#+   +#+          #
#   Created: 2026/11/18 08:45:46 by eralaima            #+#    #+#            #
#   Updated: 2026/11/30 10:40:36 by eralaima           ###   ########.fr      #
#                                                                             #
# ########################################################################### #

"""Load and validate the JSON input files of the project.

Read the function definitions and the user requests from JSON files,
then validate them with the pydantic models.
"""


import json
from typing import Any
from .models import FunctionCalling, FunctionDefinition


class ParseJson:
    """Load and validate the JSON files read by the program.

    The class keeps the function definitions and the user requests
    after validating them with the pydantic models.

    Attributes:
        _functions_name: Mapping of each function name to its
            definition.
        _prompt: Validated requests, in the order of the file.
    """

    def __init__(self) -> None:
        """Initialize empty storage for definitions and requests."""
        self._functions_name: dict[str, FunctionDefinition] = {}
        self._prompt: list[FunctionCalling] = []

    @staticmethod
    def load_file(file_name: str) -> Any:
        """Read a JSON file and return its content.

        Args:
            file_name: Path of the JSON file to read.

        Returns:
            The decoded JSON content (list, dict, etc.).

        Raises:
            OSError: If the file cannot be opened or read.
            json.JSONDecodeError: If the file is not valid JSON.
        """
        with open(file_name, "r") as file:
            content: Any = json.load(file)
        return content

    def parse_f_definition(self, content: Any) -> None:
        """Validate the function definitions and store them by name.

        Args:
            content: Decoded JSON list, each element describing one
                function.

        Raises:
            pydantic.ValidationError: If an element does not match
                ``FunctionDefinition``.
            Exception: If a key is missing in an element.
        """
        for function in content:
            try:
                definition = FunctionDefinition.model_validate(function)
                self._functions_name[function['name']] = definition
            except KeyError as e:
                raise Exception(f"Missing of key {e}")

    def parse_prompt(self, content: Any) -> None:
        """Validate the requests and store them in order.

        Args:
            content: Decoded JSON list, each element holding one
                request.

        Raises:
            pydantic.ValidationError: If an element does not match
                ``FunctionCalling``.
        """
        for prompt in content:
            calling = FunctionCalling.model_validate(prompt)
            self._prompt.append(calling)
