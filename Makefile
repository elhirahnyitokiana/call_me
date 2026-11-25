# **************************************************************************** #
#                                                                              #
#                                                         :::      ::::::::    #
#    Makefile                                           :+:      :+:    :+:    #
#                                                     +:+ +:+         +:+      #
#    By: eralaima <eralaima@student.42antananari    +#+  +:+       +#+         #
#                                                 +#+#+#+#+#+   +#+            #
#    Created: 2026/11/18 08:31:10 by eralaima          #+#    #+#              #
#    Updated: 2026/11/25 15:01:13 by eralaima         ###   ########.fr        #
#                                                                              #
# **************************************************************************** #

.PHONY: install run debug clean lint lint-strict

GOINFRE_DIR ?= $(HOME)/sgoinfre

export UV_CACHE_DIR := $(GOINFRE_DIR)/cache/uv-cache
export UV_PROJECT_ENVIRONMENT := $(GOINFRE_DIR)/cache/venv
export HF_HOME := $(GOINFRE_DIR)/cache/hf-cache
export TORCH_HOME := $(GOINFRE_DIR)/cache/torch-cache

.PHONY: install

install:
	mkdir -p "$(UV_CACHE_DIR)" "$(UV_PROJECT_ENVIRONMENT)" "$(HF_HOME)" "$(TORCH_HOME)"
	uv sync

run:
	uv run python -m src --input data/input/test.json

debug:
	uv run python -m pdb -m src

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type d -name .mypy_cache -exec rm -rf {} +
	find . -type d -name .venv -exec rm -rf {} +

lint:
	uv run flake8 . --exclude=llm_sdk
	uv run mypy . --warn-return-any \
		--warn-unused-ignores \
		--ignore-missing-imports \
		--disallow-untyped-defs \
		--check-untyped-defs \
		--exclude=llm_sdk

lint-strict:
	uv run flake8 . --exclude=llm_sdk
	uv run mypy . --strict --exclude=llm_sdk
