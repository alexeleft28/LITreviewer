import requests
import time  # Provides sleep function for rate limiting
import logging
import os


# Configure logging to display messages with INFO level or higher and include timestamp
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

def fetch_pmc_dois(query, max_results=200, out_file="pmc_dois.jsonl", year_start=None, year_end=None):
    """
    Fetch DOIs from PubMed Central for a given query.
    Filters by publication year if year_start/year_end are provided.
    Saves results as JSONL (one DOI per line, without quotes).

    Args:
        query (str): Search query string.
        max_results (int, optional): Maximum number of DOIs to fetch (default = 200).
        out_file (str, optional): Output file path to save results.
        year_start (int, optional): Minimum publication year to include.
        year_end (int, optional): Maximum publication year to include.
    """

    # Base URLs for PubMed Central E-utilities
    base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    search_url = base_url + "esearch.fcgi"  # URL for searching articles
    summary_url = base_url + "esummary.fcgi"  # URL for fetching article summaries

    dois = []  # List to store fetched DOIs
    retmax = 50  # Number of records to fetch per request

    # Loop over results in increments of retmax until max_results reached
    for start in range(0, max_results, retmax):
        logging.info(f"Fetching PMC IDs: start={start} for query '{query}'")

        # Parameters for esearch request
        search_params = {
            "db": "pmc",  # Database: PubMed Central
            "term": query,  # Search term
            "retstart": start,  # Offset for pagination
            "retmax": retmax,  # Number of results per page
            "retmode": "json"  # Return JSON
        }

        try:
            # Send GET request to esearch
            r = requests.get(search_url, params=search_params)
            r.raise_for_status()  # Raise exception if request fails
            pmc_ids = r.json()["esearchresult"]["idlist"]  # Extract list of PMC IDs

            if not pmc_ids:
                break  # Stop if no more results

            time.sleep(0.34)  # Rate limiting to avoid overwhelming server

            # Fetch article summaries using esummary
            summary_params = {"db": "pmc", "id": ",".join(pmc_ids), "retmode": "json"}
            r2 = requests.get(summary_url, params=summary_params)
            r2.raise_for_status()
            result = r2.json()

            # Process each record
            for pid, record in result["result"].items():
                if pid == "uids":
                    continue  # Skip metadata key

                # Extract DOI from article identifiers
                doi = None
                for aid in record.get("articleids", []):
                    if aid.get("idtype") == "doi":
                        doi = aid.get("value")
                        break

                # Extract publication year from pubdate
                pubdate = record.get("pubdate", "")
                pubyear = None
                if pubdate:
                    try:
                        pubyear = int(pubdate[:4])  # Take first 4 characters as year
                    except ValueError:
                        pass

                # Apply year filters if provided
                if doi:
                    if year_start and pubyear and pubyear < year_start:
                        continue
                    if year_end and pubyear and pubyear > year_end:
                        continue
                    dois.append(doi)

            time.sleep(0.34)  # Rate limiting between summary requests

        except requests.exceptions.HTTPError as e:
            logging.error(f"Request failed: {e}")
            break

    # Save collected DOIs to JSONL file
    if dois:
        os.makedirs(os.path.dirname(out_file), exist_ok=True)  # Ensure directory exists
        with open(out_file, "w", encoding="utf-8") as f:
            for doi in dois:
                f.write(doi + "\n")  # One DOI per line
        logging.info(f"Saved {len(dois)} PMC DOIs {out_file}")
    else:
        logging.info(f"No DOIs found for query '{query}'")
