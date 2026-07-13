import requests
import json
import logging
import os


# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# Base URL for Springer Metadata API (used to fetch BioMed Central articles)
BASE_URL = "https://api.springernature.com/metadata/json"

def fetch_bmc_dois(query, from_year, to_year, api_key, output_dir, max_results=300, page_size=50):
    """
    Fetch DOIs from BioMed Central (via Springer Metadata API).

    Args:
        query (str): Search query string.
        from_year (int): Start year for filtering.
        to_year (int): End year for filtering.
        api_key (str): Springer API key.
        output_dir (str): Full path to save output .jsonl file.
        max_results (int): Maximum total results to fetch.
        page_size (int): Results per request (max 50).
    """

    # Ensure the directory to save the results exists; create if necessary
    os.makedirs(os.path.dirname(output_dir), exist_ok=True)

    total_fetched = 0  # Counter for total DOIs fetched across all years
    start = 1  # Starting index for pagination

    # Open the output file for writing JSON lines (overwrite if it exists)
    with open(output_dir, "w", encoding="utf-8") as f:
        # Loop through each year in the requested range
        while total_fetched < max_results:
            # logging.info(f"Fetching BMC DOIs for query '{query}' (Year: {year})")
            logging.info(
                f"Fetching BMC DOIs for query '{query}' "
                f"(start={start}, total={total_fetched})"
            )
            # Set API request parameters
            params = {
                # "q": f"{query} AND year:{year}",  # Search query filtered by year
                "q": f"{query}",  # Search query filtered by year
                "api_key": api_key,  # Required API key
                "p": page_size,  # Number of records per request
                "s": start,  # Starting index for pagination
            }
            logging.info(f"Requesting DOIs: start={start}, params={params}")

            try:
                # Send GET request to Springer API with 30-second timeout
                resp = requests.get(BASE_URL, params=params, timeout=30)

                resp.raise_for_status()  # Raise an exception if request failed
            except requests.exceptions.RequestException as e:
                logging.error(f"Request failed: {e}")
                break

            # Parse JSON response
            data = resp.json()
            records = data.get("records", [])  # Extract list of records
            if not records:
                # Stop if no records returned
                break

            # Loop through each record and extract DOI, title, and publication date
            for rec in records:
                doi = rec.get("doi")
                title = rec.get("title")
                pub_date = rec.get("publicationDate")

                if not pub_date:
                    continue

                try:
                    pub_year = int(pub_date[:4])
                except Exception:
                    continue

                if pub_year < from_year or pub_year > to_year:
                    continue

                if doi:
                    f.write(json.dumps({
                        "doi": doi,
                        "title": title,
                        "year": pub_date
                    }) + "\n")

                    total_fetched += 1

            # Stop pagination if fewer records returned than requested (last page)
            if len(records) < page_size:
                break

            start += page_size


        # Reset pagination counter for the next year
        start = 1

    # Log completion
    logging.info(f"Saved results to {output_dir}")
