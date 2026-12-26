#!/usr/bin/env python3
"""Gate for X posts. Reads post text from stdin.
Fails (exit 1) if: over 280 characters, no blank line between
paragraphs, any paragraph is a wall of text over 200 characters,
or an em/en dash is present. Prints PASS with counts on success.
"""
import sys

text = sys.stdin.read().strip("\n")
problems = []
if len(text) > 280:
    problems.append(f"over 280 characters: {len(text)}")
paragraphs = text.split("\n\n")
if len(paragraphs) < 2:
    problems.append("no blank line between paragraphs")
for p in paragraphs:
    if "\n" in p:
        problems.append("paragraph contains a single line break, use a blank line")
    if len(p) > 200:
        problems.append(f"wall-of-text paragraph: {len(p)} characters")
if any(c in text for c in "\u2014\u2013"):
    problems.append("em/en dash present")

if problems:
    print("FAIL:", "; ".join(problems))
    sys.exit(1)
print(f"PASS: {len(text)} characters, {len(paragraphs)} paragraphs, {len(paragraphs) - 1} blank lines")
