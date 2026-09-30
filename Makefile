# **************************************************************************** #
#                                                                              #
#                                                         :::      ::::::::    #
#    Makefile                                           :+:      :+:    :+:    #
#                                                     +:+ +:+         +:+      #
#    By: eralaima <eralaima@student.42antananari    +#+  +:+       +#+         #
#                                                 +#+#+#+#+#+   +#+            #
#    Created: 2026/09/29 10:08:51 by eralaima          #+#    #+#              #
#    Updated: 2026/09/30 11:41:52 by eralaima         ###   ########.fr        #
#                                                                              #
# **************************************************************************** #

.PHONY: install run debug clean lint lint-strict

SRC = main

install:
	uv sync

run:
	uv run python3 -m src.$(SRC)
# 			--functions_definition data/input/functions_definition.json
# 			--input data/input/function_calling_tests.json

debug:
	uv run python -m pdb -m src.$(SRC)
# 			--functions_definition data/input/functions_definition.json
# 			--input data/input/function_calling_tests.json

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type d -name 

lint:
	uv run flake8 $(SRC)
	uv run mypy . --warn-return-any \
		--warn-unused-ignores \
		--ignore-missing-imports \
		--disallow-untyped-defs \
		--check-untyped-defs

lint-strict:
	uv run flake8 $(SRC)
	uv run mypy . --strict
	