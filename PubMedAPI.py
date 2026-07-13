import requests
import time  # Provides sleep function for rate limiting
import logging
import os

# Configure logging to display messages with INFO level or higher and include timestamp
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

def fetch_pubmed_dois(query, max_results=200, out_file="pubmed_dois.jsonl", year_start=None, year_end=None):
    """
    Fetch DOIs from PubMed via E-utilities (ESearch + ESummary).
    Saves plain-text DOIs (one per line) to a .jsonl file.

    Args:
        query (str): Search query string.
        max_results (int, optional): Maximum number of DOIs to fetch (default = 200).
        out_file (str, optional): Path to save output file.
        year_start (int, optional): Minimum publication year to include.
        year_end (int, optional): Maximum publication year to include.
    """

    # Base URLs for PubMed E-utilities
    base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    search_url = base_url + "esearch.fcgi"  # URL for searching articles
    summary_url = base_url + "esummary.fcgi"  # URL for fetching article summaries

    dois = []  # List to store fetched DOIs
    retmax = 50  # Number of records per request

    # Loop over results in increments of retmax until max_results reached
    for start in range(0, max_results, retmax):
        logging.info(f"PubMed search start={start} for query '{query}'")

        # Parameters for esearch request
        params = {
            "db": "pubmed",  # Database: PubMed
            "term": query,  # Search term
            "retstart": start,  # Start index for pagination
            "retmax": retmax,  # Number of results per page
            "retmode": "json"  # Return JSON
        }

        # Add year range filter if specified
        if year_start and year_end:
            params["term"] += f" AND ({year_start}:{year_end}[pdat])"

        try:
            # Send GET request to esearch
            resp = requests.get(search_url, params=params, timeout=30)
            resp.raise_for_status()  # Raise exception if request fails

            # Extract list of PubMed IDs (PMIDs)
            pmids = resp.json().get("esearchresult", {}).get("idlist", [])
            if not pmids:
                break  # Stop if no more results

            time.sleep(0.34)  # Rate limiting to avoid overwhelming server

            # Fetch article summaries using esummary
            summary_params = {
                "db": "pubmed",
                "id": ",".join(pmids),
                "retmode": "json"
            }
            resp2 = requests.get(summary_url, params=summary_params, timeout=30)
            resp2.raise_for_status()
            docs = resp2.json().get("result", {})

            # Process each record and extract DOI
            for pmid in pmids:
                record = docs.get(pmid, {})
                articleids = record.get("articleids", [])
                for aid in articleids:
                    if aid.get("idtype") == "doi":
                        dois.append(aid["value"])
                        break

            time.sleep(0.34)  # Rate limiting between summary requests

        except requests.exceptions.HTTPError as e:
            logging.error(f"PubMed request failed: {e}")
            break

    # Save collected DOIs to JSONL file
    if dois:
        os.makedirs(os.path.dirname(out_file), exist_ok=True)  # Ensure directory exists
        with open(out_file, "w", encoding="utf-8") as f:
            for doi in dois:
                f.write(doi + "\n")  # One DOI per line
        logging.info(f"Saved {len(dois)} PubMed DOIs {out_file}")
    else:
        logging.info(f"No DOIs found for query '{query}'")
