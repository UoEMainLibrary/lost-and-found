#!/usr/bin/env python
"""
Activity Validator :: Lost and Found
The University of Edinburgh, Heritage Collections
"""

import argparse
import csv
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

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


# ------------------- Source helpers -------------------

def get_source_name(path):
  return path.stem


def get_domain(path):
  if path.parent.parent.name:
    return path.parent.parent.name

  return "unknown"

# ------------------- URI loader -------------------

def load_urls(path):
  urls = []

  with path.open(
    newline="",
    encoding="utf-8"
  ) as file:

    reader = csv.reader(file)

    for row in reader:
      if not row:
        continue

      url = row[0].strip()

      if url.lower() in (
        "url",
        "domain",
        "host"
      ):
        continue

      if not url.startswith("http"):
        url = "https://" + url

      urls.append(url)

  return urls

# ------------------- URI validator -------------------

def check_url(url):
  try:
    response = requests.get(
      url,
      headers=HEADERS,
      timeout=180,
      allow_redirects=True
    )

    return (
      url,
      response.status_code
    )

  except requests.exceptions.SSLError:
    return (
      url,
      "ssl_error"
    )

  except requests.exceptions.Timeout:
    return (
      url,
      "timeout"
    )

  except requests.exceptions.ConnectionError:
    return (
      url,
      "connection_error"
    )

  except Exception:
    return (
      url,
      "error"
    )


def is_live(status):
  return (
    isinstance(status, int)
    and 200 <= status < 400
  )

# ------------------- CSV storage -------------------

def write_results(domain, source, results):
  output_dir = (
    Path("output")
    / domain
    / "__live"
  )

  output_dir.mkdir(
    parents=True,
    exist_ok=True
  )

  output_file = (
    output_dir
    / f"{source}__live.csv"
  )

  with output_file.open(
    "w",
    newline="",
    encoding="utf-8"
  ) as file:

    writer = csv.writer(file)

    writer.writerow([
      "url",
      "status"
    ])

    for row in results:
      writer.writerow(row)

  return output_file, len(results)

# ------------------- Main CLI -------------------

def main():
  parser = argparse.ArgumentParser(
    description="Check whether discovered hosts and URIs are still active"
  )

  parser.add_argument(
    "source",
    help="CSV file containing URIs"
  )

  args = parser.parse_args()
  source_file = Path(args.source)
  source_name = get_source_name(source_file)
  domain = get_domain(source_file)

  UI.line()
  UI.NAME = "ACTIVITY VALIDATOR"
  UI.log("info", "Query")
  UI.leaf(f"Source: {source_file}")
  UI.leaf("Initialising...", last=True)
  UI.line()

  try:
    urls = load_urls(source_file)

  except Exception as error:
    UI.log("error", str(error))
    return

  UI.log("ok", f"Loaded URIs: {len(urls):,}")
  UI.log("info", "Validating...")

  live = []

  with ThreadPoolExecutor(max_workers=10) as executor:
    futures = [
      executor.submit(check_url, url)
      for url in urls
    ]

    for index, future in enumerate(
      as_completed(futures),
      1
    ):
      url, status = future.result()

      live.append(
        (url, status)
      ) if is_live(status) else None

      UI.leaf(f"{index}/{len(urls)}: {status} {url}", last=index == len(urls))

  output_file, count = write_results(
    domain,
    source_name,
    live
  )

  UI.line()
  UI.log("ok", "Validation complete")
  UI.log("info", "Results")
  UI.leaf(f"Checked: {len(urls):,}")
  UI.leaf(f"Active:  {count:,}", last=True)
  UI.line()
  UI.log("info", "Output")
  UI.leaf(f"{output_file}", last=True)
  UI.line()

# ------------------- Entry point -------------------

if __name__ == "__main__":
  main()