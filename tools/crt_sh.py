#!/usr/bin/env python
"""
CRT.sh Extractor :: Lost and Found
The University of Edinburgh, Heritage Collections
"""

import argparse
import csv
import os
import sys
import time
from pathlib import Path

import requests

# ------------------- User Agent -------------------

HEADERS = {
  "User-Agent": "Lost and Found :: The University of Edinburgh, Heritage Collections"
}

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


# ------------------- URI normaliser -------------------

def normalise_domain(domain):
  return (
    domain.lower()
    .replace("http://", "")
    .replace("https://", "")
    .strip("/")
  )

# ------------------- CRT.sh API -------------------

def fetch_json(url, retries=5):
  for attempt in range(1, retries + 1):
    try:
      UI.log("info",f"Request attempt: {attempt}/{retries}")

      response = requests.get(
        url,
        headers=HEADERS,
        timeout=180,
      )

      response.raise_for_status()

      return response.json()

    except requests.RequestException as error:
      UI.log("issue", str(error))

      if attempt < retries:
        time.sleep(attempt * 3)

  raise RuntimeError(
    "Failed to fetch data from crt.sh"
  )

# ------------------- Host extraction -------------------

def extract_hosts(records, domain):
  hosts = set()

  for record in records or []:
    names = record.get(
      "name_value",
      ""
    )

    for name in names.splitlines():
      name = name.strip().lower()

      if not name:
        continue

      if name.startswith("*."):
        name = name[2:]

      if name == domain or name.endswith("." + domain):
        hosts.add(name)

  return sorted(hosts)

# ------------------- CSV storage -------------------

def load_existing(path):
  if not path.exists():
    return set()

  with path.open(
    newline="",
    encoding="utf-8",
  ) as file:
    reader = csv.reader(file)
    next(reader, None)

    return {
      row[0]
      for row in reader
      if row
    }

def save_results(path, hosts):
  existing = load_existing(path)

  with path.open(
    "a",
    newline="",
    encoding="utf-8",
  ) as file:
    writer = csv.writer(file)

    if not existing:
      writer.writerow(["host"])

    for host in hosts:
      if host not in existing:
        writer.writerow([host])

# ------------------- Main CLI -------------------

def main():
  parser = argparse.ArgumentParser(
    description="Extract hosts from CRT.sh certificate transparency logs"
  )

  parser.add_argument(
    "domain",
    help="Target to search, for example ed.ac.uk",
  )

  args = parser.parse_args()
  domain = normalise_domain(args.domain)

  outdir = Path("output") / domain / "crt_sh"

  outdir.mkdir(
    parents=True,
    exist_ok=True
  )

  hosts_file = outdir / "hosts.csv"

  url = (
    f"https://crt.sh/"
    f"?q=%.{domain}"
    f"&output=json"
  )

  UI.line()
  UI.NAME = "CRT.SH EXTRACTOR"
  UI.log("info", "Query")
  UI.leaf(f"Target: {domain}")
  UI.leaf("Source: CRT.sh certificate transparency logs")
  UI.leaf("Initialising...", last=True)
  UI.line()

  try:
    records = fetch_json(url)

  except Exception as error:
    UI.log("error", str(error))
    return

  UI.log("ok", "Certificate logs downloaded")
  UI.log("info", "Extracting...")
  UI.line()

  hosts = extract_hosts(records, domain)

  UI.log("ok", f"Extracted {len(hosts):,} hosts")

  save_results(hosts_file, hosts)

  UI.line()
  UI.log("ok", "Extraction complete")
  UI.log("info", "Results")
  UI.leaf(f"Hosts: {len(hosts):,}", last=True)
  UI.line()
  UI.log("info", "Output")
  UI.leaf(f"{hosts_file}", last=True)
  UI.line()

# ------------------- Entry point -------------------

if __name__ == "__main__":
  main()