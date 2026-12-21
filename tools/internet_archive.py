#!/usr/bin/env python
"""
Internet Archive Extractor :: Lost and Found
The University of Edinburgh, Heritage Collections
"""

import argparse
import csv
import os
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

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


def get_host(url):
  try:
    return (urlparse(url).hostname or "").lower()

  except Exception:
    return ""

# ------------------- Internet Archive CDX API -------------------

def get_pages(domain):
  endpoint = "https://web.archive.org/cdx/search/cdx"

  params = {
    "url": f"{domain}/",
    "matchType": "domain",
    "showNumPages": "true",
    "pageSize": 50,
  }

  response = requests.get(
    endpoint,
    params=params,
    headers=HEADERS,
    timeout=180,
  )

  response.raise_for_status()

  try:
    return int(response.text.strip())

  except ValueError:
    return 1


def load_internet_archive(domain):
  endpoint = "https://web.archive.org/cdx/search/cdx"
  urls = set()

  pages = get_pages(domain)

  UI.log("ok", f"Found {pages:,} pages")
  UI.log("info", "Extracting...")

  for page in range(pages):

    params = {
      "url": f"{domain}/",
      "matchType": "domain",
      "output": "txt",
      "fl": "original",
      "page": page,
      "pageSize": 50,
    }

    for attempt in range(1, 6):
      try:
        UI.leaf(f"Page {page + 1}/{pages} (Attempt: {attempt}/5)", last=page == pages - 1)

        response = requests.get(
          endpoint,
          params=params,
          headers=HEADERS,
          timeout=180,
        )

        response.raise_for_status()

        urls.update(
          line.strip()
          for line in response.text.splitlines()
          if line.strip()
        )

        break

      except requests.RequestException as error:
        UI.log("issue", str(error))
        time.sleep(attempt * 5)

  return sorted(urls)

# ------------------- URI filtering -------------------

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

  outdir = Path("output") / domain / "internet_archive"

  outdir.mkdir(
    parents=True,
    exist_ok=True
  )

  urls_file = outdir / "urls.csv"
  hosts_file = outdir / "hosts.csv"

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
    description="Extract hosts and URIs from the Internet Archive's Wayback CDX Server API"
  )

  parser.add_argument(
    "domain",
    help="Target domain to search, for example ed.ac.uk",
  )

  args = parser.parse_args()
  domain = normalise_domain(args.domain)

  UI.line()
  UI.NAME = "INTERNET ARCHIVE EXTRACTOR"
  UI.log("info", "Query")
  UI.leaf(f"Target: {domain}")
  UI.leaf("Source: Wayback CDX Server API")
  UI.leaf("Initialising...", last=True)
  UI.line()

  urls = load_internet_archive(domain)

  UI.log("ok", f"Downloaded URIs: {len(urls):,}")
  UI.log("info", "Extracting...")
  UI.line()

  urls = filter_urls(urls, domain)
  urls_file, hosts_file, url_count, host_count = write_results(domain, urls)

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