#!/usr/bin/env python3
# ########################################################################### #
#   shebang: 1                                                                #
#                                                          :::      ::::::::  #
#   models.py                                            :+:      :+:    :+:  #
#                                                      +:+ +:+         +:+    #
#   By: eralaima <eralaima@student.42antananarivo.   +#+  +:+       +#+       #
#                                                  +#+#+#+#+#+   +#+          #
#   Created: 2026/11/19 13:10:44 by eralaima            #+#    #+#            #
#   Updated: 2026/11/27 14:34:55 by eralaima           ###   ########.fr      #
#                                                                             #
# ########################################################################### #

from typing import Literal
from pydantic import BaseModel, ConfigDict


class FunctionCalling(BaseModel):
    model_config = ConfigDict(extra="forbid")
    prompt: str


class Parameters(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["number", "string", "integer", "boolean"]


class FunctionDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    description: str
    parameters: dict[str, Parameters]
    returns: Parameters


class Output(BaseModel):
    prompt: str
    name: str
    parameters: dict[str, float | str]
