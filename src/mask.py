#!/usr/bin/env python3
# ########################################################################### #
#   shebang: 1                                                                #
#                                                          :::      ::::::::  #
#   mask.py                                              :+:      :+:    :+:  #
#                                                      +:+ +:+         +:+    #
#   By: eralaima <eralaima@student.42antananarivo.   +#+  +:+       +#+       #
#                                                  +#+#+#+#+#+   +#+          #
#   Created: 2026/11/19 13:13:50 by eralaima            #+#    #+#            #
#   Updated: 2026/11/20 00:45:02 by eralaima           ###   ########.fr      #
#                                                                             #
# ########################################################################### #


from llm_sdk import Small_LLM_Model


def built_table(llm: Small_LLM_Model, function: dict[str, FunctionDefinition]) -> dict[str, list[int]]:
    table: dict[str, list[int]] = {}
    for f in function:
        table[f] = llm.encode(f).tolist()[0]
    # print(table)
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
    # print(candidate)
    return candidate

def mask_array(candidate: set[int], height: int) -> list[float]:
    array: list[float] = [float("-inf")] * height
    for _id in candidate:
        array[_id] = 0.0
    print(array)
    return array
    
