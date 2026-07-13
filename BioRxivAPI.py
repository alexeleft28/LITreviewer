import os
import requests
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

SEARCH_URL = "https://api.biorxiv.org/details/{server}/{from_date}/{to_date}?query={query}&cursor={cursor}&rows={rows}"

def fetch_biorxiv_dois(
    query,
    save_path,
    from_date,
    to_date,
    max_results,
    rows=100,
    server="biorxiv"
):
    """
    Fetch DOIs from the BioRxiv/MedRxiv API.

    Parameters
    ----------
    query : str
        Search query (e.g., "Pancreatic cancer and menadione").
    save_path : str
        Path to save the output JSONL file.
    from_date : str
        Start date (YYYY-MM-DD).
    to_date : str
        End date (YYYY-MM-DD).
    max_results : int
        Max number of results to fetch.
    rows : int
        Number of results per API page (default = 100).
    server : str
        "biorxiv" or "medrxiv".
    """
    os.makedirs(os.path.dirname(save_path), exist_ok=True)

    logging.info(f"Fetching {server} DOIs for query: {query} ({from_date} → {to_date})")

    all_dois = []
    cursor = 0

    while len(all_dois) < max_results:
        url = SEARCH_URL.format(
            server=server,
            from_date=from_date,
            to_date=to_date,
            query=query.replace(" ", "+"),
            cursor=cursor,
            rows=rows,
        )
        logging.info(f"Fetching page starting at {cursor}: {url}")

        try:
            r = requests.get(url, timeout=30)
            r.raise_for_status()
            data = r.json()
        except Exception as e:
            logging.error(f"Request failed: {e}")
            break

        collection = data.get("collection", [])
        if not collection:
            logging.info("No more results.")
            break

        for item in collection:
            doi = item.get("doi")
            if doi:
                all_dois.append(doi)

        cursor += rows

    with open(save_path, "w", encoding="utf-8") as f:
        for doi in all_dois:
            f.write(f"{doi}\n")

    logging.info(f"Saved {len(all_dois)} DOIs {save_path}")
