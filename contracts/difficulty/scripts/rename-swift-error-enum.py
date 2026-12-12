#!/usr/bin/env python3
"""Fallback: rename quicktype's Error enum so it does not clash with Swift.Error.
Prefer schema title DifficultyErrorCode so this is a no-op after generate.
"""
import pathlib
import re
import sys

path = pathlib.Path(sys.argv[1])
text = path.read_text()
if "enum DifficultyErrorCode" in text and "enum Error:" not in text:
    sys.exit(0)
text = text.replace("enum Error: String, Codable", "enum DifficultyErrorCode: String, Codable")
text = re.sub(r"\berror: Error\b", "error: DifficultyErrorCode", text)
text = re.sub(r"\berror: Error\?", "error: DifficultyErrorCode?", text)
path.write_text(text)
