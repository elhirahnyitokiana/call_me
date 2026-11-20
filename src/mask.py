#!/usr/bin/env python3
# ########################################################################### #
#   shebang: 1                                                                #
#                                                          :::      ::::::::  #
#   mask.py                                              :+:      :+:    :+:  #
#                                                      +:+ +:+         +:+    #
#   By: eralaima <eralaima@student.42antananarivo.   +#+  +:+       +#+       #
#                                                  +#+#+#+#+#+   +#+          #
#   Created: 2026/11/19 13:13:50 by eralaima            #+#    #+#            #
#   Updated: 2026/11/20 02:58:42 by eralaima           ###   ########.fr      #
#                                                                             #
# ########################################################################### #


from llm_sdk import Small_LLM_Model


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


def generate(
    llm: Small_LLM_Model,
    prompt_id: list[int],
    table: dict[str, list[int]],
    end_id: int,
    max_step: int
) -> str:
    generated: list[int] = []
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
        
