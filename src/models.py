#!/usr/bin/env python3
# ########################################################################### #
#   shebang: 1                                                                #
#                                                          :::      ::::::::  #
#   models.py                                            :+:      :+:    :+:  #
#                                                      +:+ +:+         +:+    #
#   By: eralaima <eralaima@student.42antananarivo.   +#+  +:+       +#+       #
#                                                  +#+#+#+#+#+   +#+          #
#   Created: 2026/11/19 13:10:44 by eralaima            #+#    #+#            #
#   Updated: 2026/11/25 13:00:56 by eralaima           ###   ########.fr      #
#                                                                             #
# ########################################################################### #

from typing import Literal
from pydantic import BaseModel


class FunctionCalling(BaseModel):
    prompt: str


class Parameters(BaseModel):
    type: Literal["number", "string"]


class FunctionDefinition(BaseModel):
    name: str
    description: str
    parameters: dict[str, Parameters]
    returns: Parameters
