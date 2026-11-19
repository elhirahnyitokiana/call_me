# **************************************************************************** #
#                                                                              #
#                                                         :::      ::::::::    #
#    Makefile                                           :+:      :+:    :+:    #
#                                                     +:+ +:+         +:+      #
#    By: eralaima <eralaima@student.42antananari    +#+  +:+       +#+         #
#                                                 +#+#+#+#+#+   +#+            #
#    Created: 2026/11/18 08:31:10 by eralaima          #+#    #+#              #
#    Updated: 2026/11/18 08:40:30 by eralaima         ###   ########.fr        #
#                                                                              #
# **************************************************************************** #

.PHONY: install run debug clean lint lint-strict

INPUT = data/input/function_calling_tests.json
FUNCTION = data/input/functions_definition.json
OUTPUT = data/output/function_calls.json

install:
	uv sync

run:
	uv run python -m src --functions_definition $(FUNCTION) --input $(INPUT) --output $(OUTPUT)

debug:
	uv run python -m pdb -m src

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type d -name .mypy_cache -exec rm -rf {} +

lint:
	uv run flake8 . --exclude=.venv
	uv run mypy . --warn-return-any \
		--warn-unused-ignores \
		--ignore-missing-imports \
		--disallow-untyped-defs \
		--check-untyped-defs

lint-strict:
	uv run flake8 . --exclude=.venv
	uv run mypy . --strict