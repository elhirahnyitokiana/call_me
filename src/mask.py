#!/usr/bin/env python3
# ########################################################################### #
#   shebang: 1                                                                #
#                                                          :::      ::::::::  #
#   mask.py                                              :+:      :+:    :+:  #
#                                                      +:+ +:+         +:+    #
#   By: eralaima <eralaima@student.42antananarivo.   +#+  +:+       +#+       #
#                                                  +#+#+#+#+#+   +#+          #
#   Created: 2026/11/19 13:13:50 by eralaima            #+#    #+#            #
#   Updated: 2026/11/27 16:05:06 by eralaima           ###   ########.fr      #
#                                                                             #
# ########################################################################### #


from llm_sdk import Small_LLM_Model
from enum import Enum, auto
import json
from .models import FunctionDefinition
from typing import Any


def built_table(
    llm: Small_LLM_Model,
    function: dict[str, FunctionDefinition]
) -> dict[str, list[int]]:
    """Encoding all function definition by llm."""
    table: dict[str, list[int]] = {}
    for f in function:
        table[f] = llm.encode(f).tolist()[0]
    return table


def token_authorized(
    table: dict[str, list[int]],
    genered: list[int],
    end_id: int
) -> set[int]:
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
    text = (
        "Select the function that best matches the user's request"
        "Write the parameters that best matches with the type of"
        "function parameters request"
        "and the correct value in the correct regex if necessary"
    )
    text += "Available functions:\n"
    for f in function.values():
        params = ", ".join(
            f"{param}: {spec}"
            for param, spec in f.parameters.items()
        )
        text += f"- {f.name}({params}): {f.description}\n"
    text += "\n"
    text += '{"prompt": "' + json.dumps(request) + '", "name": "'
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
    return OTHER_ASCII.get((state, char))


def is_valid(state: State) -> bool:
    return state in (State.INTEGER, State.DOUBLE)


def built_string(
    llm: Small_LLM_Model, ids_quote: int
) -> tuple[list[str], set[int], set[int], int]:
    length = len(llm.get_logits_from_input_ids([ids_quote]))
    string = [""] * length
    for _id in range(length):
        string[_id] = llm.decode([_id])
    ids_string: set[int] = set()
    ids_end: set[int] = set()
    for _id in range(length):
        s = string[_id]
        if not s:
            continue
        if "\ufffd" in s:
            continue
        before = s.split('"', 1)[0]
        if any(ord(c) < 32 or ord(c) == 127 for c in before):
            continue
        if '"' in s:
            ids_end.add(_id)
        else:
            ids_string.add(_id)
    candidate_str = ids_string | ids_end
    return (string, candidate_str, ids_end, length)


def token_authorized_param(
    state: State,
    ids_nb: dict[int, str],
    end_id: int
) -> set[int]:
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
) -> Any:
    generated: list[int] = []
    for _ in range(max_step):
        concatenation = prompt_id + generated
        logits = llm.get_logits_from_input_ids(concatenation)
        candidate = token_authorized(table, generated, end_id)
        mask = mask_array(candidate, len(logits))
        masks = [m + l for m, l in zip(mask, logits)]
        token = max(range(len(masks)), key=masks.__getitem__)
        if token == end_id:
            break
        generated.append(token)
    return llm.decode(generated)


def generate_number(
    llm: Small_LLM_Model,
    text: list[int],
    ids_nb: dict[int, str],
    end_id: int,
    max_step: int
) -> tuple[float, list[int]]:
    state: State = State.BEGIN
    value = ""
    context = text
    for _ in range(max_step):
        logits = llm.get_logits_from_input_ids(context)
        candidate = token_authorized_param(state, ids_nb, end_id)
        mask = mask_array(candidate, len(logits))
        masks = [m + l for m, l in zip(mask, logits)]
        token = max(range(len(masks)), key=masks.__getitem__)
        if token == end_id:
            break
        char = ids_nb[token]
        state_check = check_state(state, char)
        if state_check is None:
            break
        state = state_check
        value = value + char
        context = context + [token]
    if not is_valid(state):
        raise Exception("Invalid state")
    return (float(value), context)


def generate_string(
    llm: Small_LLM_Model,
    text: list[int],
    candidate_str: set[int],
    string: list[str],
    ids_end: set[int],
    max_step: int
) -> tuple[str, list[int]]:
    value = ""
    mask = mask_array(candidate_str, len(string))
    context = text
    for step in range(max_step):
        logits = llm.get_logits_from_input_ids(context)
        masks = [m + l for m, l in zip(mask, logits)]
        token = max(range(len(masks)), key=masks.__getitem__)
        if token in ids_end:
            rest = string[token].split('"', 1)[0]
            if rest:
                value += rest
                context = context + llm.encode(rest).tolist()[0]
            return (value, context)
        value += string[token]
        context = context + [token]
    raise ValueError(
        f"String value not closed after {max_step} tokens: {value!r}"
    )


def generate_param(
    llm: Small_LLM_Model,
    function: FunctionDefinition,
    context: list[int],
    ids_nb: dict[int, str],
    ids_comma: int,
    ids_accolade: int,
    ids_end: set[int],
    candidate_str: set[int],
    string: list[str],
    max_step: int
) -> dict[str, float | str]:
    context = context + llm.encode('", "parameters": {').tolist()[0]
    result: dict[str, float | str] = {}
    for i, (name, parameters) in enumerate(function.parameters.items()):
        context = context + llm.encode('"' + name + '": ').tolist()[0]
        end_id = ids_accolade if i == len(
            function.parameters) - 1 else ids_comma
        if parameters.type in ["number", "integer"]:
            (nb, context) = generate_number(
                llm, context, ids_nb, end_id, max_step)
            if parameters.type == "integer":
                result[name] = int(nb)
            else:               
                result[name] = nb
        elif parameters.type == "string":
            context = context + llm.encode('"').tolist()[0]
            (value, context) = generate_string(
                llm, context, candidate_str, string, ids_end, max_step)
            try:
                value = json.loads('"' + value + '"')
            except json.JSONDecodeError:
                pass
            context = context + llm.encode('"').tolist()[0]
            result[name] = value
        else:
            raise Exception("Unknown type of parameters")
        if i != len(function.parameters) - 1:
            context = context + llm.encode(", ").tolist()[0]
    return result
