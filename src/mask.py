#!/usr/bin/env python3
# ########################################################################### #
#   shebang: 1                                                                #
#                                                          :::      ::::::::  #
#   mask.py                                              :+:      :+:    :+:  #
#                                                      +:+ +:+         +:+    #
#   By: eralaima <eralaima@student.42antananarivo.   +#+  +:+       +#+       #
#                                                  +#+#+#+#+#+   +#+          #
#   Created: 2026/11/19 13:13:50 by eralaima            #+#    #+#            #
#   Updated: 2026/11/24 11:34:38 by eralaima           ###   ########.fr      #
#                                                                             #
# ########################################################################### #


from llm_sdk import Small_LLM_Model
from enum import Enum, auto


def built_table(llm: Small_LLM_Model, function: dict[str, FunctionDefinition]) -> dict[str, list[int]]:
    table: dict[str, list[int]] = {}
    for f in function:
        table[f] = llm.encode(f).tolist()[0]
    return table

def token_autorised(table: dict[str, list[int]], genered: list[int], end_id: int) -> set[int]:
    candidate: set[int] = set()
    n = len(genered)
    for ids in table.values():
        if ids[:n] == genered:
            if len(ids) == n:
                candidate.add(end_id)
            else:
                candidate.add(ids[n])
    return candidate

def mask_array(candidate: set[int], height: int) -> list[float]:
    array: list[float] = [float("-inf")] * height
    for _id in candidate:
        array[_id] = 0.0
    return array


def built_prompt(
    function: dict[str, FunctionDefinition],
    request: str
) -> str:
    text = "Select the function that best matches the user's request."
    for f in function.values():
        text += f.name + f.description
    text += request
    text += '{"name": "'
    return text

class State(Enum):
    BEGIN = auto()
    AFTER_DOT = auto()
    INTEGER = auto()
    AFTER_MINUS = auto()
    DOUBLE = auto()


DIGIT_ASCII = "0123456789"
OTHER_ASCII: dict[tuple[State, str], State] = {
    (State.BEGIN, "-"): State.AFTER_MINUS,
    (State.INTEGER, "."): State.AFTER_DOT
}
AFTER_DIGIT_ASCII: dict[State, State] = {
    State.BEGIN: State.INTEGER,
    State.AFTER_DOT: State.DOUBLE,
    State.INTEGER: State.INTEGER,
    State.AFTER_MINUS: State.INTEGER,
    State.DOUBLE: State.DOUBLE
}


def check_state(state: State, char: str) -> State | None:
    if len(char) == 1 and char in DIGIT_ASCII:
        return AFTER_DIGIT_ASCII.get(state)
    return AFTER_DIGIT_ASCII.get((state, char))

def is_valid(state: State) -> bool:
    return state in (State.INTEGER, State.DOUBLE)

def token_autorised_param(state: str, ids_nb: dict[str, int], end_id: int) -> set[int]:
    candidate = set()
    for _id, char in ids_nb.items():
        if check_state(state, char) is not None:
            candidate.add(_id)
    if is_valid(state):
        candidate.add(end_id)
    return candidate

def generate_name(
    llm: Small_LLM_Model,
    prompt_id: list[int],
    table: dict[str, list[int]],
    end_id: int,
    max_step: int
) -> str:
    generated: list[int] = []
    ids_nb = {}
    for c in "0123456789.-":
        ids = llm.encode(c).tolist()[0]
        if len(ids) != 1:
            raise Exception("Unknown character")
        ids_nb[c] = ids[0]
    ids_comma = llm.encode(",").tolist()[0]
    ids_accolade = llm.encode("}").tolist()[0]
    for _ in range(max_step):
        concatenation = prompt_id + generated
        logits = llm.get_logits_from_input_ids(concatenation)
        candidate = token_autorised(table, generated, end_id)
        mask = mask_array(candidate, len(logits))
        masks = [m + l for m, l in zip(mask, logits)]
        token = max(range(len(masks)), key=masks.__getitem__)
        if token == end_id:
            break
        generated.append(token)
    return llm.decode(generated)

def generate_param(
    llm: Small_LLM_Model,
    text: str,
    ids_nb: dict[str, int],
    end_id: int,
    max_step: int
) -> (float, str):
    
        
