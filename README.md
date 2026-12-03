*This project has been created as part of the 42 curriculum by eralaima.*

<pre>
 ██████╗ █████╗ ██╗     ██╗         ███╗   ███╗███████╗    ███╗   ███╗ █████╗ ██╗   ██╗██████╗ ███████╗
██╔════╝██╔══██╗██║     ██║         ████╗ ████║██╔════╝    ████╗ ████║██╔══██╗╚██╗ ██╔╝██╔══██╗██╔════╝
██║     ███████║██║     ██║         ██╔████╔██║█████╗      ██╔████╔██║███████║ ╚████╔╝ ██████╔╝█████╗  
██║     ██╔══██║██║     ██║         ██║╚██╔╝██║██╔══╝      ██║╚██╔╝██║██╔══██║  ╚██╔╝  ██╔══██╗██╔══╝  
╚██████╗██║  ██║███████╗███████╗    ██║ ╚═╝ ██║███████╗    ██║ ╚═╝ ██║██║  ██║   ██║   ██████╔╝███████╗
 ╚═════╝╚═╝  ╚═╝╚══════╝╚══════╝    ╚═╝     ╚═╝╚══════╝    ╚═╝     ╚═╝╚═╝  ╚═╝   ╚═╝   ╚═════╝ ╚══════╝
</pre>

# Call_me_maybe

## Description

**Call_me_maybe** is a project from the 42 curriculum that introduces *function calling* in Large Language Models (LLMs).

LLMs are good at understanding and generating human language, but they do not naturally produce structured, machine-executable output. Function calling bridges this gap: it translates a natural-language request into a precise function call with typed arguments.

Small models, such as the 0.6B-parameter model used here, are unreliable at producing structured output. When simply prompted to answer in JSON, they may succeed only about 30% of the time, whereas production systems reach 99%+ reliability with models of the same size.

Using constrained decoding, this project makes `Qwen/Qwen3-0.6B` generate valid and schema-compliant JSON function calls from natural-language prompts.

How it works ?

1. The prompts are read from `data/input/function_calling_tests.json`.
2. The available functions are read from `data/input/functions_definition.json`.
3. For each prompt, the model selects the most suitable function and its arguments.
4. The result is written as valid JSON to `data/output/function_calls.json`.

The implementation is designed around `Qwen/Qwen3-0.6B`, but other models can be used as well.

## Algorithm explanation

### Background concepts

- **Tokenizer.** A tokenizer splits raw text into smaller units called tokens (words, subwords or characters) and maps each token to an integer ID. This is how a model turns a string into a sequence of integers it can process, and back.
- **Byte Pair Encoding (BPE).** BPE is a subword tokenization algorithm. It starts from individual characters (or bytes) and iteratively merges the most frequent pair of adjacent symbols, which produces a vocabulary of subwords. It lets a model handle rare or unseen words without an unbounded vocabulary.
- **Logits and logits processor.** At each step, the model outputs one raw score (logit) per token in its vocabulary. A logits processor modifies these scores before the next token is selected.
- **Mask.** In this project, the mask is a binary vector with one entry per token of the vocabulary. At each generation step, a state machine determines which tokens keep the partial output valid:
    - `1` (allowed): the token's logit is left unchanged.
    - `0` (forbidden): the token's logit is set to `-inf`, so it can never be selected.

### Constrained decoding

Constrained decoding is an inference-time technique that forces a language model to produce output matching a given format, such as JSON. At every generation step, a token mask removes every token that would violate the target schema, which guarantees that the final output is syntactically valid.

### Handling each parameter type

The same algorithm is applied to every parameter, adapted to its type:

- **number / integer**: a state machine tracks what has already been generated (sign, digits, decimal point) and predicts which characters are allowed next.
- **string**: generation continues freely until the closing quote is produced, which signals the end of the string.
- **boolean**: only two values are possible (`true` and `false`), so the mask restricts the model to these two and lets it choose between them.

## Design decisions

- Pydantic for validation: Pydantic validates data at runtime from Python type hints. It was chosen because it makes validation simple and raises detailed errors that point to the exact field that is invalid.
- Plain Python lists instead of NumPy: Python lists are used instead of NumPy arrays. This keeps the project lighter and avoids an additional dependency.
- ChatML prompt format: The prompt follows the ChatML format used by Qwen. It separates system instructions, user requests and assistant responses with explicit delimiters, so the model can reliably tell them apart:

```
<|im_start|>system
{text}<|im_end|>
<|im_start|>user
{request}<|im_end|>
<|im_start|>assistant
<think>
```

### Performance analysis

Analysis by perf_counter of time python module.

- Minimum of generation: 4.10s
- Maximum of generation: 23.77s
- Average: 10.17s
- Total of 11 prompts generation: 1min52s

## Challenges faced

- Output not matching the expected format (regex): The model's output sometimes failed the regex check. Using the ChatML prompt format fixed this,
because the model then follows the expected structure more reliably.
- Negative numbers: Negative numbers needed explicit handling in the number state machine. The decoder now accepts a leading minus sign and ensures that the generated value remains a valid number.
- Preventing crashes: To avoid crashing on unexpected errors, the imports and the main logic are wrapped in `try/except`
blocks that report a clear error message instead of a traceback.

## Testing strategy

The implementation is validated by running the 11 prompts of `data/input/function_calling_tests.json`. A run is considered correct when all of the following hold:

- **Mask**: the mask is correct, meaning the allowed tokens have a value of `0.0` and all the others `-inf`.
- **Function name**: the selected function name matches the expected one.
- **Parameters**: the parameters match the types required by the function definition.
- **Structure**: the parameters are returned as a dictionary (`dict`).
- **Output**: the final result is valid JSON.

## Example usage

The program accepts the following options:

- `--functions_definition`: path to the JSON file that defines the available functions.
- `--input`: path to the JSON file that contains the prompts.
- `--output`: path to the generated results file.

Example of `functions_definition.json`:

```
[
    {
        "name": "fn_greet",
        "description": "Generate a greeting message for a person by name.",
        "parameters": {
            "name": {
                "type": "string"
            }
        },
            "returns": {
                "type": "string"
        }
    }
]
```

Example of `function_calling_test.json`:

```
[
    {
        "prompt": "Greet shrek"
    }
]
```

Example of `function_calling_results.json`:

```
[
    {
        "prompt": "Greet shrek",
        "name": "fn_greet",
        "parameters": {
            "name": "shrek"
        }
    }
]
```

Example of output in terminal:

```
═══════════════════════════════════════════════════════════════════════════

        PROMPT      Greet shrek
        NAME        fn_greet
        PARAMETERS  {'name': 'shrek'}

~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
```

## Instructions

### Installation

Install the dependencies with either of the following:

```bash
uv sync
```

```bash
make install
```

`make install` also sets the cache directories in `sgoinfre` (so nothing is stored in the home directory) and removes the cache afterwards. The equivalent manual commands are:

```bash
export UV_CACHE_DIR="$HOME/sgoinfre/cache/uv-cache"
export UV_PROJECT_ENVIRONMENT="$HOME/sgoinfre/cache/venv"
export HF_HOME="$HOME/sgoinfre/cache/hf-cache"
export TORCH_HOME="$HOME/sgoinfre/cache/torch-cache"
mkdir -p "$UV_CACHE_DIR" "$UV_PROJECT_ENVIRONMENT" "$HF_HOME" "$TORCH_HOME"
uv sync
```

### Execution

| Command | Description |
|---|---|
| `make run` | Runs the program with `uv run python -m src`, using the installed dependencies. |
| `make debug` | Runs the program in debug mode with `pdb`. |
| `make clean` | Removes temporary files and caches (`__pycache__`, `.mypy_cache`, ...). |
| `make lint` | Runs `flake8` and `mypy` (see below). |
| `make lint-strict` | (Optional) Runs `flake8` and `mypy --strict`. |

`make lint` runs:

```bash
uv run flake8 . --exclude=llm_sdk
uv run mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports \
  --disallow-untyped-defs --check-untyped-defs --exclude=llm_sdk
```

It checks code style and type hints.

## Resources

- [Hugging Face LLM Course](https://huggingface.co/learn/llm-course): learning about LLMs and tokenizers.
- [`time.perf_counter()` in Python](https://www.geeksforgeeks.org/python/time-perf_counter-function-in-python): measuring performance.

### AI usage

AI was used for the following tasks:

- Restructuring the README and correcting its spelling and grammar.
- Providing learning resources and explaining the concepts of constrained decoding step by step.
- Writing some tests to avoid crashes.
- Helping with the animated banner in the terminal output.