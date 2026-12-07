#!/usr/bin/env python3
"""Rename quicktype's Error enum so it does not clash with Swift.Error."""
import pathlib
import re
import sys

path = pathlib.Path(sys.argv[1])
text = path.read_text()
text = text.replace("enum Error: String, Codable", "enum DifficultyErrorCode: String, Codable")
text = re.sub(r"\berror: Error\b", "error: DifficultyErrorCode", text)
text = re.sub(r"\berror: Error\?", "error: DifficultyErrorCode?", text)
path.write_text(text)
