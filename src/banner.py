#!/usr/bin/env python3
# ########################################################################### #
#   shebang: 1                                                                #
#                                                          :::      ::::::::  #
#   banner.py                                            :+:      :+:    :+:  #
#                                                      +:+ +:+         +:+    #
#   By: eralaima <eralaima@student.42antananarivo.   +#+  +:+       +#+       #
#                                                  +#+#+#+#+#+   +#+          #
#   Created: 2026/11/25 15:16:44 by eralaima            #+#    #+#            #
#   Updated: 2026/11/30 10:39:36 by eralaima           ###   ########.fr      #
#                                                                             #
# ########################################################################### #

"""Provide the ASCII banner and its terminal animation."""


import sys
import time

CLEAR = "\033c"
CYAN = "\033[96m"
WHITE_BOLD = "\033[1;97m"
BLUE = "\033[34m"
RESET = "\033[0m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"


def animate_banner(banner: str) -> None:
    """Display a banner with a two-phase terminal animation.

    Reveal the banner column by column in cyan, then sweep a bright
    beam across it from left to right. The banner ends in bold white.

    Args:
        banner: Multi-line ASCII art to animate. Leading and trailing
            newlines are ignored.
    """
    print(CLEAR)
    lines = banner.strip("\n").splitlines()
    height = len(lines)
    width = max(len(line) for line in lines)
    padded = [line.ljust(width) for line in lines]

    sys.stdout.write(HIDE_CURSOR)
    try:
        for col in range(0, width + 1, 2):
            if col > 0:
                sys.stdout.write(f"\033[{height}A")
            for line in padded:
                sys.stdout.write(f"{CYAN}{line[:col]}{RESET}\n")
            sys.stdout.flush()
            time.sleep(0.012)

        for beam in range(-8, width + 8, 3):
            sys.stdout.write(f"\033[{height}A")
            for line in padded:
                rendered = []
                for i, ch in enumerate(line):
                    if abs(i - beam) <= 2:
                        rendered.append(f"{WHITE_BOLD}{ch}{RESET}")
                    elif abs(i - beam) <= 5:
                        rendered.append(f"{CYAN}{ch}{RESET}")
                    else:
                        rendered.append(f"{BLUE}{ch}{RESET}")
                sys.stdout.write("".join(rendered) + "\n")
            sys.stdout.flush()
            time.sleep(0.018)

        sys.stdout.write(f"\033[{height}A")
        for line in padded:
            sys.stdout.write(f"{WHITE_BOLD}{line}{RESET}\n")
        sys.stdout.flush()
    finally:
        sys.stdout.write(SHOW_CURSOR)
