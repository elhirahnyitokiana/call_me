#!/usr/bin/env python3
# ########################################################################### #
#   shebang: 1                                                                #
#                                                          :::      ::::::::  #
#   mask.py                                              :+:      :+:    :+:  #
#                                                      +:+ +:+         +:+    #
#   By: eralaima <eralaima@student.42antananarivo.   +#+  +:+       +#+       #
#                                                  +#+#+#+#+#+   +#+          #
#   Created: 2026/11/19 13:13:50 by eralaima            #+#    #+#            #
#   Updated: 2026/12/01 14:54:32 by eralaima           ###   ########.fr      #
#                                                                             #
# ########################################################################### #

"""Provide constrained decoding helpers for the function calling task.

Build the token tables, the prompt and the logits masks, and generate
function names and parameters with a small language model. Numbers are
validated by a state machine and strings by token filtering.
"""


try:
    from llm_sdk import Small_LLM_Model
except ModuleNotFoundError as e:
    print(f"Error: {e}")
    sys.exit(1)
from enum import Enum, auto
import json
from .models import FunctionDefinition
from typing import Any


def built_table(
    llm: Small_LLM_Model,
    function: dict[str, FunctionDefinition]
) -> dict[str, list[int]]:
    """Encode all function definition by llm.

    Iterate over the keys of ``function`` and tokenize each one with
    the tokenizer of ``llm``. The resulting table is later used to
    constrain decoding to valid function names.

    Args:
        function: Mapping of function names to their definitions.
            Only the keys (the names) are encoded.
        llm: Model whose tokenizer is used to encode the names.

    Returns:
        A dictionary mapping each function name to its list of token
        ids, without special tokens.
    """
    table: dict[str, list[int]] = {}
    for f in function:
        table[f] = llm.encode(f).tolist()[0]
    return table


def token_authorized(
    table: dict[str, list[int]],
    genered: list[int],
    end_id: int
) -> set[int]:
    """Return the token ids allowed as the next token.

    Scan every token sequence in ``table`` and keep those whose
    beginning matches the already generated ids ``genered``. For each
    match, the next id of the sequence is authorized. If the sequence
    is already fully generated, ``end_id`` is authorized instead.

    Args:
        table: Mapping of each candidate string to its list of token ids.
        genered: Token ids generated so far.
        end_id: Id of the end-of-sequence token, authorized once a
            candidate sequence is complete.

    Returns:
        The set of token ids that can validly follow ``genered``.
    """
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
    """Build an additive logits mask from the authorized token ids.

    Create a list of ``height`` values filled with ``-inf``, then set
    to ``0.0`` the positions listed in ``candidate``. Adding this mask
    to the logits leaves authorized tokens unchanged and makes every
    other token impossible to sample.

    Args:
        candidate: Token ids that are allowed as the next token.
        height: Size of the vocabulary, i.e. the length of the logits
            vector the mask is applied to.

    Returns:
        A list of ``height`` floats: ``0.0`` for the ids in
        ``candidate`` and ``-inf`` for all the others.
    """
    array: list[float] = [float("-inf")] * height
    for _id in candidate:
        try:
            array[_id] = 0.0
        except IndexError:
            break
    return array


def built_prompt(
    function: dict[str, FunctionDefinition],
    request: str
) -> str:
    """Build the chat prompt used to ask the model to answer a request.

    Write a system message that lists every available function with
    its parameters and description, followed by the user request. The
    prompt uses the Qwen chat template and ends with an empty
    ``<think>`` block, so the model starts directly with its answer.

    Args:
        function: Mapping of function names to their definitions. Each
            definition provides a name, a description and typed
            parameters, which are listed in the system message.
        request: Natural language request of the user.

    Returns:
        The full prompt string, ready to be encoded and fed to the
        model.
    """
    text = (
        "Select the function that best matches the user's request, "
        "then fill its parameters. A string parameter is copied from the "
        "request when the request quotes it; when the request "
        "describes a pattern, write a short regex. "
        "Stop each value as soon as it is complete.\n\n"
        "Available functions:\n"
    )
    for f in function.values():
        params = ", ".join(
            f"{param}: {spec.type}"
            for param, spec in f.parameters.items()
        )
        text += f"- {f.name}({params}): {f.description}\n"

    return (
        f"<|im_start|>system\n{text}<|im_end|>\n"
        f"<|im_start|>user\n{request}<|im_end|>\n"
        f"<|im_start|>assistant\n"
        f"<think>\n\n</think>\n\n"
    )


class State(Enum):
    """States of the finite-state machine that validates a number.

    The machine reads a number one character at a time. It accepts
    an optional leading minus sign, a sequence of digits, and an
    optional fractional part introduced by a dot.

    Attributes:
        BEGIN: Initial state, nothing has been read yet.
        AFTER_MINUS: A leading ``-`` has been read.
        INTEGER: At least one digit of the integer part has been read.
        AFTER_DOT: The ``.`` has been read, no fractional digit yet.
        DOUBLE: At least one digit of the fractional part has been
            read.
    """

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
    """Return the next state of the number state machine for a character.

    If ``char`` is a single digit, the transition is looked up in
    ``AFTER_DIGIT_ASCII``. Otherwise it is looked up in
    ``OTHER_ASCII`` with the pair ``(state, char)``.

    Args:
        state: Current state of the state machine.
        char: Character to read. Any string is accepted, but only a
            single character can trigger a transition.

    Returns:
        The state reached after reading ``char``, or ``None`` if no
        transition exists, meaning the character is rejected.
    """
    if len(char) == 1 and char in DIGIT_ASCII:
        return AFTER_DIGIT_ASCII.get(state)
    return OTHER_ASCII.get((state, char))


def is_valid(state: State) -> bool:
    """Return whether the state accepts a complete number.

    A number is complete when at least one digit has been read, either
    in the integer part or in the fractional part. States such as
    ``BEGIN``, ``AFTER_MINUS`` and ``AFTER_DOT`` are not final, because
    the number is still missing digits.

    Args:
        state: State of the state machine after reading a string.

    Returns:
        ``True`` if ``state`` is ``INTEGER`` or ``DOUBLE``, ``False``
        otherwise.
    """
    return state in (State.INTEGER, State.DOUBLE)


def built_string(
    llm: Small_LLM_Model, ids_quote: int
) -> tuple[list[str], set[int], set[int], int]:
    r"""Classify every token of the vocabulary for generating a JSON string.

    Decode each token id and keep those that can appear inside a JSON
    string value. Tokens that are empty, contain ``\\ufffd`` or have a
    control character before a closing quote are rejected.

    Args:
        llm: Model whose tokenizer and vocabulary are used.
        ids_quote: Id of any token (typically the quote token). It is
            only used to run the model once and read the size of the
            logits vector, i.e. the vocabulary size.

    Returns:
        A tuple ``(string, candidate_str, ids_end, length)`` where:

        - ``string``: decoded text of each token id, indexed by id.
        - ``candidate_str``: ids of all tokens allowed inside a
          string, including those that close it.
        - ``ids_end``: ids of the allowed tokens that contain a double
          quote and therefore end the string.
        - ``length``: size of the vocabulary.
    """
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


def built_bool(llm: Small_LLM_Model) -> dict[str, list[int]]:
    """Encode the boolean literals into token ids.

    Tokenize ``" true"`` and ``" false"`` with the tokenizer of ``llm``.
    Each literal keeps its leading space, so the ids match a boolean
    written after ``"name":`` in the generated JSON.

    Args:
        llm: Model whose tokenizer is used to encode the literals.

    Returns:
        A dictionary with the keys ``"true"`` and ``"false"``, each
        mapped to its list of token ids.
    """
    true = llm.encode(" true").tolist()[0]
    false = llm.encode(" false").tolist()[0]
    return {"true": true, "false": false}


def token_authorized_param(
    state: State,
    ids_nb: dict[int, str],
    end_id: int
) -> set[int]:
    """Return the token ids allowed while generating a number.

    Keep every token of ``ids_nb`` whose text is accepted by the number
    state machine from ``state``. If ``state`` already forms a complete
    number, ``end_id`` is also authorized so the value can be closed.

    Args:
        state: Current state of the number state machine.
        ids_nb: Mapping of token ids to their decoded text, restricted
            to the tokens that may appear in a number.
        end_id: Id of the token that ends the value, authorized only
            when ``state`` is valid.

    Returns:
        The set of token ids that can validly follow the current state.
    """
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
    """Generate a function name with constrained decoding.

    At each step, query the model for the logits of the next token and
    mask every token that cannot continue a name of ``table``. The
    best remaining token is appended to the output. Generation stops
    when ``end_id`` is chosen or after ``max_step`` tokens.

    Args:
        llm: Model used to compute the logits.
        prompt_id: Token ids of the prompt given to the model.
        table: Mapping of each valid function name to its token ids.
        end_id: Id of the token that ends the name.
        max_step: Maximum number of tokens to generate.

    Returns:
        The decoded generated name, without the end token.
    """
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
    """Generate a number with constrained decoding.

    At each step, query the model for the logits of the next token and
    mask every token that the number state machine rejects from the
    current state. The best remaining token is appended to the value.
    Generation stops when ``end_id`` is chosen, when the chosen token
    is rejected, or after ``max_step`` tokens.

    Args:
        llm: Model used to compute the logits.
        text: Token ids of the context given to the model.
        ids_nb: Mapping of token ids to their decoded text, restricted
            to the tokens that may appear in a number.
        end_id: Id of the token that ends the number.
        max_step: Maximum number of tokens to generate.

    Returns:
        A tuple ``(value, context)`` where ``value`` is the generated
        number as a float and ``context`` is ``text`` extended with the
        generated token ids.

    Raises:
        Exception: If the generated text is not a complete number when
            generation stops.
    """
    state: State = State.BEGIN
    value = ""
    context = text
    finished = False
    for _ in range(max_step):
        logits = llm.get_logits_from_input_ids(context)
        candidate = token_authorized_param(state, ids_nb, end_id)
        mask = mask_array(candidate, len(logits))
        masks = [m + l for m, l in zip(mask, logits)]
        token = max(range(len(masks)), key=masks.__getitem__)
        if token == end_id:
            finished = True
            break
        char = ids_nb[token]
        state_check = check_state(state, char)
        if state_check is None:
            break
        state = state_check
        value = value + char
        context = context + [token]
    if not finished:
        raise ValueError(
            f"Number not terminated after {max_step} tokens: {value}>")
    if not is_valid(state):
        raise ValueError("Invalid state")
    return (float(value), context)


def generate_string(
    llm: Small_LLM_Model,
    text: list[int],
    candidate_str: set[int],
    string: list[str],
    ids_end: set[int],
    max_step: int
) -> tuple[str, list[int]]:
    """Generate a string with constrained decoding.

    Pick the best allowed token at each step. A token of ``ids_end``
    closes the string, and only the text before its quote is kept.

    Args:
        llm: Model used to compute the logits.
        text: Token ids of the context given to the model.
        candidate_str: Token ids allowed inside a string, including
            those that close it.
        string: Decoded text of each token id, indexed by id.
        ids_end: Ids of the allowed tokens that contain a double
            quote and therefore end the string.
        max_step: Maximum number of tokens to generate.

    Returns:
        A tuple ``(value, context)`` where ``value`` is the generated
        string without the closing quote and ``context`` is ``text``
        extended with the generated token ids.

    Raises:
        ValueError: If the string is not closed after ``max_step``
            tokens.
    """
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


def generate_bool(
    llm: Small_LLM_Model,
    context: list[int],
    bool_table: dict[str, list[int]],
    end_id: int,
    max_step: int
) -> tuple[bool, list[int]]:
    """Generate a boolean with constrained decoding.

    At each step, mask every token that cannot continue ``true`` or
    ``false`` and pick the best allowed token. Generation stops when
    ``end_id`` is chosen, then the decoded word is converted to a bool.

    Args:
        llm: Model used to compute the logits.
        context: Token ids of the context given to the model.
        bool_table: Mapping of ``"true"`` and ``"false"`` to their
            token ids.
        end_id: Id of the token that ends the boolean.
        max_step: Maximum number of tokens to generate.

    Returns:
        A tuple ``(value, context)`` where ``value`` is the generated
        boolean and ``context`` is the input context extended with the
        generated token ids.

    Raises:
        ValueError: If ``end_id`` is not chosen after ``max_step``
            tokens.
        ValueError: If the decoded word is neither ``true`` nor
            ``false``.
    """
    generated: list[int] = []
    finished = False
    for _ in range(max_step):
        concatenation = context + generated
        logits = llm.get_logits_from_input_ids(concatenation)
        candidate = token_authorized(bool_table, generated, end_id)
        mask = mask_array(candidate, len(logits))
        masks = [m + l for m, l in zip(mask, logits)]
        token = max(range(len(masks)), key=masks.__getitem__)
        if token == end_id:
            finished = True
            break
        generated.append(token)
    if not finished:
        raise ValueError("Value limited")
    word = llm.decode(generated).strip()
    if word not in bool_table.keys():
        raise ValueError("Unknown value")
    return (word == "true", context + generated)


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
    """Generate the parameters of a function with constrained decoding.

    Write the ``"parameters"`` JSON key, then generate each parameter
    of ``function`` as a number or a string according to its type.

    Args:
        llm: Model used to compute the logits.
        function: Definition of the function whose parameters are
            generated. Each parameter provides a name and a type.
        context: Token ids of the context given to the model.
        ids_nb: Mapping of token ids to their decoded text, restricted
            to the tokens that may appear in a number.
        ids_comma: Id of the token that ends a number followed by
            another parameter.
        ids_accolade: Id of the token that ends the number of the last
            parameter.
        ids_end: Ids of the allowed tokens that contain a double
            quote and therefore end the string.
        candidate_str: Token ids allowed inside a string, including
            those that close it.
        string: Decoded text of each token id, indexed by id.
        max_step: Maximum number of tokens to generate.

    Returns:
        A dictionary mapping each parameter name to its generated
        value: an ``int`` or a ``float`` for numbers, a ``str`` for
        strings.

    Raises:
        ValueError: If a string is not closed after ``max_step``
            tokens.
        Exception: If a generated text is not a complete number when
            generation stops.
        Exception: If a parameter has an unknown type.
    """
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
        elif parameters.type == "boolean":
            bool_table = built_bool(llm)
            (boole, context) = generate_bool(
                llm, context, bool_table, end_id, max_step)
            result[name] = boole
        else:
            raise Exception("Unknown type of parameters")
        if i != len(function.parameters) - 1:
            context = context + llm.encode(", ").tolist()[0]
    return result
