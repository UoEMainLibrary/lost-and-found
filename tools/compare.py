#!/usr/bin/env python
"""
Registry Comparator :: Lost and Found
The University of Edinburgh, Heritage Collections
"""

import argparse
import csv
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

csv.field_size_limit(2**31 - 1)

# ------------------- Terminal UI -------------------

class UI:
  SYMBOLS = {
    "info":  "[▪]",
    "ok":    "[✓]",
    "error": "[✕]",
    "issue": "[-]",
  }

  COLORS = {
    "info":  None,
    "ok":    (140, 224, 0),
    "error": (219, 47, 47),
    "issue": (255, 169, 0),
  }

  ANSI = {
    "info":  "39",
    "ok":    "32",
    "error": "31",
    "issue": "33",
  }

  ENABLED = not os.environ.get("NO_COLOR") and (sys.stdout.isatty() or bool(os.environ.get("FORCE_COLOR")))
  TRUECOLOR = os.environ.get("COLORTERM") in ("truecolor", "24bit")
  NAME = os.path.splitext(os.path.basename(sys.argv[0]))[0].replace("_", " ").upper().replace("CRT SH", "CRT.SH")
  RULE = "─" * 32
  _banner = False

  @classmethod
  def paint(cls, text, kind):
    if not cls.ENABLED:
      return text
    code = "38;2;{};{};{}".format(*cls.COLORS[kind]) if cls.TRUECOLOR and cls.COLORS[kind] else cls.ANSI[kind]
    return f"\033[{code}m{text}\033[0m"

  @classmethod
  def dim(cls, text):
    return f"\033[2m{text}\033[0m" if cls.ENABLED else text

  @classmethod
  def banner(cls):
    if cls._banner:
      return
    cls._banner = True
    print(cls.NAME)
    print(cls.dim(cls.RULE))

  @classmethod
  def log(cls, kind, message):
    cls.banner()
    mark = cls.paint("▪", kind) if cls.ENABLED else cls.SYMBOLS[kind]
    print(f"{mark} {message}")

  @classmethod
  def tree(cls, lines, indent=""):
    for i, line in enumerate(lines):
      cls.leaf(line, last=i == len(lines) - 1, indent=indent)

  @classmethod
  def leaf(cls, text, last=False, indent=""):
    print(f"{indent}{cls.dim('└─' if last else '├─')} {text}")

  @staticmethod
  def line():
    print()


# ------------------- Domain normaliser -------------------

def normalise_domain(domain):
  return (
    domain.lower()
    .replace("http://", "")
    .replace("https://", "")
    .strip("/")
  )

def extract_domain(value):
  value = value.strip()

  if "://" in value:
    parsed = urlparse(value)

    return (
      parsed.hostname
      or ""
    )

  return value.split(
    ":",
    1
  )[0]

# ------------------- Domain loader -------------------

def load_domains(path):
  domains = set()

  if not path.exists():
    raise FileNotFoundError(path)

  with path.open(
    encoding="utf-8",
    errors="replace"
  ) as file:

    first_line = file.readline()
    file.seek(0)

    header = [
      column.strip().lower()
      for column in first_line.split(",")
    ]

    is_csv = any(
      column in {
        "url",
        "domain",
        "host"
      }
      for column in header
    )

    if is_csv:
      reader = csv.DictReader(file)

      for row in reader:
        value = (
          row.get("url")
          or row.get("domain")
          or row.get("host")
          or ""
        )

        if not value:
          continue

        domain = normalise_domain(
          extract_domain(value)
        )

        if domain:
          domains.add(domain)

    else:
      for line in file:
        line = line.strip()

        if (
          not line
          or line.startswith("#")
        ):
          continue

        domain = normalise_domain(
          extract_domain(line)
        )

        if domain:
          domains.add(domain)

  return domains

# ------------------- Output helpers -------------------

def get_source_name(path):
  if path.parent.name:
    return path.parent.name

  return path.stem


def save_results(path, domains):
  with path.open(
    "w",
    newline="",
    encoding="utf-8",
  ) as file:

    writer = csv.writer(file)

    writer.writerow(["domain"])

    for domain in sorted(domains):
      writer.writerow([domain])

# ------------------- Main CLI -------------------

def main():
  parser = argparse.ArgumentParser(
    description="Compare two registries to identify new hosts and URIs"
  )

  parser.add_argument(
    "input",
    help="Input registry",
  )

  parser.add_argument(
    "comparison",
    help="Comparison registry",
  )

  args = parser.parse_args()
  input_file = Path(args.input)
  comparison_file = Path(args.comparison)

  try:
    domain = normalise_domain(
      comparison_file.parents[1].name
    )

  except IndexError:
    domain = normalise_domain(
      comparison_file.parent.name
      or comparison_file.stem
    )

  output_dir = (
    Path("output")
    / domain
    / "__comparisons"
  )

  output_dir.mkdir(
    parents=True,
    exist_ok=True
  )

  input_name = get_source_name(
    input_file
  )

  comparison_name = get_source_name(
    comparison_file
  )

  output_file = (
    output_dir
    / f"{input_name}__{comparison_name}.csv"
  )

  UI.line()
  UI.NAME = "REGISTRY COMPARATOR"
  UI.log("info", "Query")
  UI.leaf(f"Target: {domain}")
  UI.leaf(f"Input:      {input_name}")
  UI.leaf(f"Comparison: {comparison_name}")
  UI.leaf("Initialising...", last=True)
  UI.line()

  try:
    UI.log("info", "Loading input registry...")

    input_domains = load_domains(input_file)

    UI.log("info", "Loading comparison registry...")

    comparison_domains = load_domains(comparison_file)

  except (
    FileNotFoundError,
    PermissionError,
    UnicodeError,
    csv.Error,
    OSError,
  ) as error:
    UI.log("error", str(error))
    return

  new_domains = (comparison_domains - input_domains)
  common_domains = (comparison_domains & input_domains)

  UI.log("ok", "Analysis complete")
  UI.log("info", "Results")
  UI.leaf(f"Common: {len(common_domains):,}")
  UI.leaf(f"New:    {len(new_domains):,}", last=True)
  UI.line()

  save_results(output_file, new_domains)

  UI.log("info", "Output")
  UI.leaf(f"{output_file}", last=True)
  UI.line()

# ------------------- Entry point -------------------

if __name__ == "__main__":
  main()