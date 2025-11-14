# Crypto VC Co-Investment Network

## Overview
This project analyzes the crypto VC co-investment network using a **weighted investor-investor** projection built from DropsTab Pro API snapshots. The report and notebook examine network structure (degree, eigenvector, betweenness), community structure, a core view with recent leadership overlay, residual deployment vs. centrality, and brokers. The analysis is performed offline on saved snapshots, so no API calls occur during computation.

## Files
- `data/raw/results_overview.json` - most important numbers from API calls
- `figures/` - final plots used in the report
- `Crypto_Co_Investors.ipynb` - end-to-end analysis
- `Crypto_Co_Investors.pdf` - written report about the analysis 
- `DropsTab.py` - standalone script for API calls, and to create local JSON snapshots
- `README.md` - this file
- `requirements.txt` - Python dependencies

Raw JSON snapshots as well as derived `.parquet` and `.graphml` files are **not published** here (see "Data Access & Licensing" below).

## Data Access & Licensing
This project uses the **DropsTab Pro API** under a paid license. Per typical API terms, the raw **JSON snapshot files** and any **derived tables** built directly from them are **not redistributed publicly** in this repository. The code (`DropsTab.py` and the notebook) is provided so that users with their **own** DropsTab credentials can regenerate the data locally.

If you have a DropsTab Pro API key, you can:
1. Place it in `DropsTab_API_key.txt` (API key on the first line).
2. Install dependencies from `requirements.txt`.
3. Run `DropsTab.py` to fetch snapshots into `data/raw/`.
4. Execute `Capstone_Project.ipynb` to reproduce processed tables and figures.

Note: The investor-investor graph includes isolates (degree 0) for completeness, but they do not affect edge counts or top-k results.