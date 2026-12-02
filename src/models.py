#!/usr/bin/env python3
# ########################################################################### #
#   shebang: 1                                                                #
#                                                          :::      ::::::::  #
#   models.py                                            :+:      :+:    :+:  #
#                                                      +:+ +:+         +:+    #
#   By: eralaima <eralaima@student.42antananarivo.   +#+  +:+       +#+       #
#                                                  +#+#+#+#+#+   +#+          #
#   Created: 2026/11/19 13:10:44 by eralaima            #+#    #+#            #
#   Updated: 2026/12/02 08:20:11 by eralaima           ###   ########.fr      #
#                                                                             #
# ########################################################################### #

"""Define the pydantic models of the function calling project.

The models validate the function definitions and the user requests,
and describe the structure of the generated output.
"""


from typing import Literal
import sys
try:
    from pydantic import BaseModel, ConfigDict
except ModuleNotFoundError as e:
    print(f"Error: {e}")
    sys.exit(1)


class FunctionCalling(BaseModel):
    """Represent one natural language request to process.

    Attributes:
        prompt: Request written by the user.
    """

    model_config = ConfigDict(extra="forbid")
    prompt: str


class Parameters(BaseModel):
    """Describe the type of a parameter or of a return value.

    Attributes:
        type: Name of the type, one of ``number``, ``string``,
            ``integer`` or ``boolean``.
    """

    model_config = ConfigDict(extra="forbid")
    type: Literal["number", "string", "integer", "boolean"]


class FunctionDefinition(BaseModel):
    """Describe a function that the model can choose to call.

    Attributes:
        name: Name of the function.
        description: Short explanation of what the function does.
        parameters: Mapping of each parameter name to its type.
        returns: Type of the value returned by the function.
    """

    model_config = ConfigDict(extra="forbid")
    name: str
    description: str
    parameters: dict[str, Parameters]
    returns: Parameters


class Output(BaseModel):
    """Represent the result generated for one request.

    Attributes:
        prompt: Request that was processed.
        name: Name of the function selected by the model.
        parameters: Mapping of each parameter name to its generated
            value.
    """

    prompt: str
    name: str
    parameters: dict[str, float | str]
