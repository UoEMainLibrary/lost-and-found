#!/usr/bin/env python
"""
Common Crawl Extractor :: Lost and Found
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
  return domain.lower().replace("http://", "").replace("https://", "").strip("/")


def get_host(url):
  try:
    return (urlparse(url).hostname or "").lower()
  except Exception:
    return ""

# ------------------- Common Crawl CDX URI index -------------------

def load_indexes(latest=False):
  r = requests.get(
    "https://index.commoncrawl.org/collinfo.json",
    headers=HEADERS,
    timeout=30,
  )
  r.raise_for_status()

  indexes = [
    i["cdx-api"]
    for i in r.json()
    if i.get("id", "").startswith("CC-MAIN") and i.get("cdx-api")
  ]

  return indexes[:1] if latest else indexes

# ------------------- CSV storage -------------------

def load_existing(path):
  if not path.exists():
    return set()

  with path.open(newline="", encoding="utf-8") as f:
    reader = csv.reader(f)
    next(reader, None)
    return {row[0] for row in reader if row}

# ------------------- Extraction engine -------------------

def crawl(endpoint, domain, seen_hosts, seen_urls, hosts_writer, urls_writer):
  params = {
    "url": f"*.{domain}/*",
    "output": "json",
    "pageSize": 2000,
  }

  try:
    r = requests.get(
      endpoint,
      headers=HEADERS,
      params=params,
      stream=True,
      timeout=180,
    )

    if r.status_code != 200:
      UI.log("error", f"HTTP {r.status_code}")
      return

    for line in r.iter_lines():
      if not line:
        continue

      try:
        data = json.loads(line)
        url = data.get("url")

        if not url:
          continue

        host = get_host(url)

        if not host.endswith(domain):
          continue

        if url not in seen_urls:
          seen_urls.add(url)
          urls_writer.writerow([url])

        if host not in seen_hosts:
          seen_hosts.add(host)
          hosts_writer.writerow([host])

      except Exception:
        continue

  except requests.RequestException as e:
    UI.log("error", str(e))

def main():
  parser = argparse.ArgumentParser(
    description="Extract hosts and URIs from Common Crawl CDX URI Index"
  )

  parser.add_argument(
    "domain",
    help="Target to search, for example ed.ac.uk",
  )

  parser.add_argument(
    "--latest",
    action="store_true",
    help="Only use the latest Common Crawl CDX URI Index",
  )

  args = parser.parse_args()
  domain = normalise_domain(args.domain)

  outdir = Path("output") / domain / "common_crawl"
  outdir.mkdir(parents=True, exist_ok=True)

  hosts_file = outdir / "hosts.csv"
  urls_file = outdir / "urls.csv"

  UI.line()
  UI.NAME = "COMMON CRAWL EXTRACTOR"
  UI.log("info", "Query")
  UI.leaf(f"Target: {domain}")
  UI.leaf(f"Mode:   {'Latest index' if args.latest else 'All indexes'}")
  UI.leaf("Initialising...", last=True)
  UI.line()

  indexes = load_indexes(args.latest)

  UI.log("ok", f"Loaded indexes: {len(indexes):,}")
  UI.log("info", "Extracting...")
  UI.line()

  seen_hosts = load_existing(hosts_file)
  seen_urls = load_existing(urls_file)

  with (
    hosts_file.open("a", newline="", encoding="utf-8") as hh,
    urls_file.open("a", newline="", encoding="utf-8") as uh,
  ):
    hw = csv.writer(hh)
    uw = csv.writer(uh)

    if not seen_hosts:
      hw.writerow(["host"])

    if not seen_urls:
      uw.writerow(["url"])

    for i, endpoint in enumerate(indexes, 1):
      UI.leaf(f"Searching index: {i}/{len(indexes)}...")
      UI.leaf(f"Endpoint: {endpoint}")

      crawl(endpoint, domain, seen_hosts, seen_urls, hw, uw)

      UI.log("ok", f"Extracted {len(seen_hosts):,} hosts and {len(seen_urls):,} URIs")
      UI.line()

  UI.log("ok", "Extraction complete")
  UI.log("info", "Results")
  UI.leaf(f"Hosts: {len(seen_hosts):,}")
  UI.leaf(f"URIs:  {len(seen_urls):,}", last=True)
  UI.line()
  UI.log("info", "Output")
  UI.leaf(f"{hosts_file}")
  UI.leaf(f"{urls_file}", last=True)
  UI.line()

# ------------------- Entry point -------------------

if __name__ == "__main__":
  main()