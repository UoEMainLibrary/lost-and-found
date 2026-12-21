#!/usr/bin/env python
"""
UKWA Extractor :: Lost and Found
The University of Edinburgh, Heritage Collections
"""

import argparse
import csv
import json
from pathlib import Path
from urllib.parse import urlparse

import os
import requests
import sys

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


def get_host(url):
  try:
    return (urlparse(url).hostname or "").lower()
  except Exception:
    return ""

# ------------------- UKWA seed lists loader -------------------

def load_source(source):
  if source.startswith(("http://", "https://")):
    response = requests.get(
      source,
      headers=HEADERS,
      timeout=180,
    )

    response.raise_for_status()

    return response.text

  path = Path(source)

  if not path.exists():
    raise FileNotFoundError(path)

  with path.open(
    encoding="utf-8"
  ) as file:
    return file.read()

# ------------------- Extraction engine -------------------

def extract_urls(data):
  urls = set()

  try:
    records = json.loads(data)

    for record in records:
      url = record.get(
        "Primary Seed",
        ""
      )

      if url:
        urls.add(url)

  except json.JSONDecodeError:
    reader = csv.DictReader(
      data.splitlines()
    )

    for row in reader:
      url = row.get(
        "Primary Seed",
        ""
      )

      if url:
        urls.add(url)

  return sorted(urls)

# ------------------- Target filter -------------------

def filter_urls(urls, domain):
  results = set()

  for url in urls:
    host = get_host(url)

    if not host:
      continue

    if host == domain or host.endswith("." + domain):
      results.add(url)

  return sorted(results)

# ------------------- CSV storage -------------------

def write_results(domain, urls):
  output_dir = Path("output") / domain / "ukwa"

  output_dir.mkdir(
    parents=True,
    exist_ok=True
  )

  urls_file = output_dir / "urls.csv"
  hosts_file = output_dir / "hosts.csv"

  hosts = sorted({
    get_host(url)
    for url in urls
    if get_host(url)
  })

  with urls_file.open(
    "w",
    newline="",
    encoding="utf-8",
  ) as file:
    writer = csv.writer(file)

    writer.writerow(["url"])

    for url in urls:
      writer.writerow([url])

  with hosts_file.open(
    "w",
    newline="",
    encoding="utf-8",
  ) as file:
    writer = csv.writer(file)

    writer.writerow(["host"])

    for host in hosts:
      writer.writerow([host])

  return (
    urls_file,
    hosts_file,
    len(urls),
    len(hosts),
  )

# ------------------- Main CLI -------------------

def main():
  parser = argparse.ArgumentParser(
    description="Extract hosts and URIs from UKWA seed lists"
  )

  parser.add_argument(
    "source",
    help="UKWA seed list CSV/JSON file or URI",
  )

  parser.add_argument(
    "domain",
    help="Target to search, for example ed.ac.uk",
  )

  args = parser.parse_args()
  domain = normalise_domain(args.domain)

  UI.line()
  UI.NAME = "UKWA EXTRACTOR"
  UI.log("info", "Query")
  UI.leaf(f"Target: {domain}")
  UI.leaf(f"Source: {args.source}")
  UI.leaf("Initialisng...", last=True)

  try:
    data = load_source(args.source)

  except Exception as error:
    UI.log("error", str(error))
    return

  UI.log("ok", "UKWA seed list loaded")
  UI.log("info", "Extracting...")

  urls = extract_urls(data)

  UI.log("ok", f"Extracted {len(urls):,} URIs")
  UI.log("info", "Filtering results...")

  urls = filter_urls(urls, domain)
  urls_file, hosts_file, url_count, host_count = write_results(domain, urls)

  UI.line()
  UI.log("ok", "Extraction complete")
  UI.log("info", "Results")
  UI.leaf(f"URIs:  {url_count:,}")
  UI.leaf(f"Hosts: {host_count:,}", last=True)
  UI.line()
  UI.log("info", "Output")
  UI.leaf(f"{urls_file}")
  UI.leaf(f"{hosts_file}", last=True)
  UI.line()

# ------------------- Entry point -------------------

if __name__ == "__main__":
  main()