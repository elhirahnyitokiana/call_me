#!/usr/bin/env python3
# ########################################################################### #
#   shebang: 1                                                                #
#                                                          :::      ::::::::  #
#   main.py                                              :+:      :+:    :+:  #
#                                                      +:+ +:+         +:+    #
#   By: eralaima <eralaima@student.42antananarivo.   +#+  +:+       +#+       #
#                                                  +#+#+#+#+#+   +#+          #
#   Created: 2026/09/29 15:28:37 by eralaima            #+#    #+#            #
#   Updated: 2026/09/30 15:06:14 by eralaima           ###   ########.fr      #
#                                                                             #
# ########################################################################### #

from llm_sdk import Small_LLM_Model

def main():
    list_logit = {}
    candidate = []
    llm = Small_LLM_Model()
    historical = llm.encode("fn").tolist()[0]
    function = ["fn_add_numbers", "fn_greet", "fn_reverse_string", "fn_get_square_root", "fn_substitute_string_with_regex"]
    for f in function:
        list_logit[f] = llm.encode(f).tolist()[0]
    for k, v in list_logit.items():
        if v[:len(historique)] == historical:
            candidate.append(k)
    print(candidate)


if __name__ == "__main__":
    main()
