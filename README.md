# Lost and Found

## Overview

*Lost and Found* is an OSINT toolkit for mapping the web estate of an organisation. Uncover forgotten hosts and URIs. It finds retired services, archived web pages and content missing from existing web estate registries, and shows where the gaps in web archive coverage lie.

It can help answer questions such as:

   - What URIs exist under a domain?
   - What content has been captured historically?
   - What exists outside our current registry?
   - Which forgotten services are still online?
   - Where are the gaps in web archive coverage?

*Lost and Found* was developed to support web archiving and web estate mapping at [Heritage Collections, The University of Edinburgh](https://library.ed.ac.uk/heritage-collections).

## Installation

   1. Clone the repository:

      ```bash
      git clone https://github.com/UoEMainLibrary/lost-and-found.git
      cd lost-and-found
      ```

   2. Install Python ([download Python](https://python.org/downloads))

   3. Install dependencies:

      ```bash
      pip install -r requirements.txt
      ```

   4. Create a uniquely named folder inside the [`input/`](input/) folder, then place your web estate registry file in that folder. For example:

      ```
      input/
      └── my_registry/
          └── urls.csv
      ```

> [!TIP]
> Your registry should be a CSV file containing URIs that *Lost and Found* can extract and process. It may originate from any source, including existing inventories, CMS exports, previous crawl outputs, web archive seed lists, or manually curated URI collections.

## Usage

![Internet Archive Extractor running in a terminal](assets/media/images/cli.gif)

   1. Discover hosts and URIs under a domain using one of the available [Discovery Tools](#toolkit):

      ```bash
      python tools/internet_archive.py ed.ac.uk
      ```

   2. Compare discovered hosts and URIs against your existing registry:

      ```bash
      python tools/compare.py input/my_registry/urls.csv output/ed.ac.uk/internet_archive/hosts.csv
      ```

   3. Check whether discovered hosts and URIs are still active:

      ```bash
      python tools/validate.py output/ed.ac.uk/__comparisons/my_registry__internet_archive.csv
      ```

<div id="toolkit"></div>

## Toolkit

Tools in the *Lost and Found* toolkit are grouped by purpose:

   - **🧲 Discovery Tools**: discover hosts and URIs from external web archives and datasets
   - **🔎 Analysis Tools**: process discovered hosts and URIs, compare results and validate findings

| Tool                                                             | Purpose                                                                                                                                                                    | File                                                   |
|------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------|
| 🧲 [**Internet Archive Extractor**](#-internet-archive-extractor) | Extract hosts and URIs from Internet Archive's [Wayback CDX Server API](https://github.com/internetarchive/wayback/tree/master/wayback-cdx-server)                         | [`internet_archive.py`](tools/internet_archive.py)     |
| 🧲 [**Common Crawl Extractor**](#-common-crawl-extractor)      | Extract hosts and URIs from the [Common Crawl CDX URI Index](https://index.commoncrawl.org)                                                                                | [`common_crawl.py`](tools/common_crawl.py)             |
| 🧲 [**UKWA Extractor**](#-ukwa-extractor)                      | Extract hosts and URIs from [UKWA seed lists](https://bl.iro.bl.uk/collections/5379d014-1774-46e1-a96a-7089e7c814a3?locale=en)                                             | [`ukwa.py`](tools/ukwa.py)                             |
| 🧲 [**CRT.sh Extractor**](#-crtsh-extractor)                   | Extract hosts from [CRT.sh certificate transparency logs](https://crt.sh)                                                                                                  | [`crt_sh.py`](tools/crt_sh.py)                         |
| 🧲 [**archive.today Extractor**](#-archivetoday-extractor)     | Extract hosts and URIs from search results of [archive.today](https://archive.ph)                                                                                          | [`archive_today.user.js`](tools/archive_today.user.js) |
| 🧲 [**googleDork Extractor**](#-googledork-extractor)          | Extract hosts from Google Search results using [googleDorks (dorking)](https://web.archive.org/web/20021208144443/http://johnny.ihackstuff.com/security/googleDorks.shtml) | [`googledork.user.js`](tools/googledork.user.js)       |
| 🔎 [**Registry Comparator**](#-registry-comparator)            | Compare two registries to identify new hosts and URIs                                                                                                                      | [`compare.py`](tools/compare.py)                       |
| 🔎 [**Activity Validator**](#-activity-validator)              | Check whether discovered hosts and URIs are still active                                                                                                                   | [`validate.py`](tools/validate.py)                     |

### Workflow

The recommended *Lost and Found* discovery workflow is:

```mermaid
flowchart TD
   A{Select Discovery Tool}
   A --> B[🧲 Internet Archive Extractor]
   A --> C[🧲 Common Crawl Extractor]
   A --> D[🧲 UKWA Extractor]
   A --> E[🧲 CRT.sh Extractor]
   A --> F[🧲 archive.today Extractor]
   A --> G[🧲 googleDork Extractor]
   B --> X[Extract hosts and URIs]
   C --> X
   D --> X
   E --> X
   F --> X
   G --> X
   X --> H{Compare Against Registry?<br/>🔎 Registry Comparator}
   H -->|Yes| I{Already Known?}
   H -->|No| K[New Discovery]
   I -->|Yes| J[Ignore]
   I -->|No| K
   K --> L[Check Status<br/>🔎 Activity Validator]
   L --> M{HTTP Response<br/>2xx / 3xx?}
   M -->|Yes| N[(Save Active Discovery)]
   M -->|No| O[Ignore]
   N --> P[(Add to Main Registry)]
```

## Instructions

### 🧲 Internet Archive Extractor

<details>

<summary>Click to expand</summary>
⠀

Run [`internet_archive.py`](tools/internet_archive.py) to extract hosts and URIs from Internet Archive's [Wayback CDX Server API](https://github.com/internetarchive/wayback/tree/master/wayback-cdx-server).

#### Functions

  1. Search the Internet Archive for hosts and URIs under a domain:

      ```bash
      python tools/internet_archive.py ed.ac.uk
      ```

#### Results

   - Results are written to:

      ```
      output/
      └── ed.ac.uk/
          └── internet_archive/
              ├── hosts.csv
              └── urls.csv
      ```
      
   - `urls.csv` contains discovered URIs and `hosts.csv` contains unique hosts.

<p align="right"><a href="#toolkit">Back up to the toolkit ↑</a></p>

</details>

### 🧲 Common Crawl Extractor

<details>

<summary>Click to expand</summary>
⠀

Run [`common_crawl.py`](tools/common_crawl.py) to extract hosts and URIs from the [Common Crawl CDX URI Index](https://index.commoncrawl.org).

#### Functions

  1. Search all Common Crawl indexes for hosts and URIs under a domain:

      ```bash
      python tools/common_crawl.py ed.ac.uk
      ```

  2. Search latest Common Crawl index for hosts and URIs under a domain:

      ```bash
      python tools/common_crawl.py ed.ac.uk --latest
      ```

#### Results

   - Results are written to:

      ```
      output/
      └── ed.ac.uk/
          └── common_crawl/
              ├── hosts.csv
              └── urls.csv
      ```

   - `urls.csv` contains discovered URIs and `hosts.csv` contains unique hosts.

<p align="right"><a href="#toolkit">Back up to the toolkit ↑</a></p>

</details>

### 🧲 UKWA Extractor

<details>

<summary>Click to expand</summary>
⠀

Run [`ukwa.py`](tools/ukwa.py) to extract hosts and URIs from [UKWA seed lists](https://bl.iro.bl.uk/collections/5379d014-1774-46e1-a96a-7089e7c814a3?locale=en).

#### Functions

  1. Search a local UKWA seed list (JSON/CSV) for hosts and URIs under a domain:

      ```bash
      python tools/ukwa.py input/ukwa/urls.csv ed.ac.uk
      ```

  2. Search a remote UKWA seed list (JSON/CSV) for hosts and URIs under a domain:

      ```bash
      python tools/ukwa.py https://librarylabs.ed.ac.uk/Annotation_Curation_Tool_Metadata-Collection_Seed_List_JSON.json ed.ac.uk
      ```

#### Results

   - Results are written to:

      ```
      output/
      └── ed.ac.uk/
          └── ukwa/
              ├── hosts.csv
              └── urls.csv
      ```

   - `urls.csv` contains discovered URIs and `hosts.csv` contains unique hosts.

<p align="right"><a href="#toolkit">Back up to the toolkit ↑</a></p>

</details>

### 🧲 CRT.sh Extractor

<details>

<summary>Click to expand</summary>
⠀

Run [`crt_sh.py`](tools/crt_sh.py) to extract hosts from [CRT.sh certificate transparency logs](https://crt.sh).

#### Functions

  1. Search CRT.sh certificate transparency logs for hosts under a domain:

      ```bash
      python tools/crt_sh.py ed.ac.uk
      ```

#### Results

   - Results are written to:

      ```
      output/
      └── ed.ac.uk/
          └── crt_sh/
              └── hosts.csv
      ```

<p align="right"><a href="#toolkit">Back up to the toolkit ↑</a></p>

</details>

### 🧲 archive.today Extractor

<details>

<summary>Click to expand</summary>
⠀

Use [`archive_today.user.js`](tools/archive_today.user.js) to extract hosts and URIs from search results of [archive.today](https://archive.ph).

⚠️ [archive.today](https://archive.ph) can be a useful research tool, but users should be aware of concerns surrounding the service. See [Wikipedia's archive.today guidance](https://en.wikipedia.org/wiki/Wikipedia:Archive.today_guidance/) for more details.

#### Installation

  1. Install a userscript manager such as Tampermonkey ([install Tampermonkey](https://tampermonkey.net))

  2. Open the userscript in your browser ([open userscript](https://github.com/UoEMainLibrary/lost-and-found/raw/refs/heads/main/tools/archive_today.user.js))

  3. Wait for Tampermonkey to detect the userscript, then click **Install**

#### Functions

  1. Open the archive.today "wildcard" search page ([https://archive.ph/search/?q=*](https://archive.ph/search/?q=*))

  2. Append your target domain after the existing *. in the search query and click **Search** ([pre-filled search](https://archive.ph/search/?q=*.ed.ac.uk)).

  3. Click **Start** in the userscript interface and wait for it to process all available results pages

  4. Wait until the extraction process is complete, then click **Export** to download the results or **Copy** to copy them to your clipboard

  5. Click **Reset** to clear stored results before starting a new search

#### Results

   - Exported results will be saved to your Downloads folder. We recommend adding the results to the repository under:

        output/
        └── ed.ac.uk/
            └── archive_today/
                └── urls.csv

<p align="right"><a href="#toolkit">Back up to the toolkit ↑</a></p>

</details>

### 🧲 googleDork Extractor

<details>

<summary>Click to expand</summary>
⠀

Use [`googledork.user.js`](tools/googledork.user.js) to extract hosts from Google Search results using [googleDorks (dorking)](https://web.archive.org/web/20021208144443/http://johnny.ihackstuff.com/security/googleDorks.shtml).

#### Installation

  1. Install a userscript manager such as Tampermonkey ([install Tampermonkey](https://tampermonkey.net))

  2. Open the userscript in your browser ([open userscript](https://github.com/UoEMainLibrary/lost-and-found/raw/refs/heads/main/tools/googledork.user.js))

  3. Wait for Tampermonkey to detect the userscript, then click **Install**

#### Functions

  1. Perform a Google search using one or [googleDorks (dorking)](https://web.archive.org/web/20021208144443/http://johnny.ihackstuff.com/security/googleDorks.shtml) search operators. A collection of search operators can be found in this [googleDork (dorking) cheat sheet](https://gist.github.com/sundowndev/283efaddbcf896ab405488330d1bbc06)

  2. Click **Start** in the userscript interface and wait for it to process all available results pages

  3. Wait until the extraction process is complete, then click **Export** to download the results or **Copy** to copy them to your clipboard

  4. Click **Reset** to clear stored results before starting a new search

#### Results

   - Exported results will be saved to your Downloads folder. We recommend adding the results to the repository under:

        output/
        └── ed.ac.uk/
            └── googledork/
                └── urls.csv

<p align="right"><a href="#toolkit">Back up to the toolkit ↑</a></p>

</details>

### 🔎 Registry Comparator

<details>

<summary>Click to expand</summary>
⠀

Run [`compare.py`](tools/compare.py) to compare two registries to identify new hosts and URIs.

#### Functions

  1. Compare discovered hosts and URIs against your existing registry:

      ```bash
      python tools/compare.py input/my_registry/urls.csv output/ed.ac.uk/internet_archive/hosts.csv
      ```

#### Results

   - Output files are named using the folder names of the compared sources:

      ```bash
      my_registry__internet_archive.csv
      ```
   - Results are written to:

      ```
      output/
      └── ed.ac.uk/
          └── __comparisons/
              ├── my_registry__internet_archive.csv 
              └── ...
      ```

<p align="right"><a href="#toolkit">Back up to the toolkit ↑</a></p>

</details>

### 🔎 Activity Validator

<details>

<summary>Click to expand</summary>
⠀

Run [`validate.py`](tools/validate.py) to check whether discovered hosts and URIs are still active. Treats HTTP `2xx` and `3xx` responses as active.

#### Functions

  1. Check whether discovered hosts and URIs are still active:

      ```bash
      python tools/validate.py output/ed.ac.uk/__comparisons/my_registry__internet_archive.csv
      ```

#### Results

   - Output files are named automatically using the source file name:

      ```bash
      my_registry__internet_archive__live.csv
      ```

   - Results are written to:

      ```
      output/
      └── ed.ac.uk/
          └── __live/
              ├── my_registry__internet_archive__live.csv
              └── ...
              
      ```

<p align="right"><a href="#toolkit">Back up to the toolkit ↑</a></p>

</details>

## Credits

Developed by [Overbrowsing](https://overbrowsing.com) at the [Institute for Design Informatics, The University of Edinburgh](https://designinformatics.org).

## Citing

If you use, implement, or reference this project, please cite it as '*Lost and Found*' and include clear attribution in publications, software, or documentation where appropriate.

## Licenses

*Lost and Found* is licensed under [Apache 2.0](https://tldrlegal.com/license/apache-license-2-0-apache-2-0). For full licensing details, see the [LICENSE](/LICENSE) file.