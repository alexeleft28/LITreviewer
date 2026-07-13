import os
import requests
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# Template URL for medRxiv API search. {server}, {from_date}, {to_date}, {query}, {cursor}, {rows} will be replaced dynamically
SEARCH_URL = "https://api.medrxiv.org/details/{server}/{from_date}/{to_date}?query={query}&cursor={cursor}&rows={rows}"

def fetch_medrxiv_dois(query, save_path, from_date, to_date, max_results, rows=100, server="medrxiv"):
    """
    Fetch DOIs from the medRxiv or bioRxiv API.

    Parameters
    ----------
    query : str
        Search query (e.g., "Pancreatic cancer and menadione").
    save_path : str
        Path to save the output file containing DOIs (one per line).
    from_date : str
        Start date for search in YYYY-MM-DD format.
    to_date : str
        End date for search in YYYY-MM-DD format.
    max_results : int
        Maximum number of DOIs to fetch.
    rows : int, optional
        Number of results per API page (default = 100).
    server : str, optional
        Which server to query: "medrxiv" or "biorxiv" (default = "medrxiv").
    """

    # Ensure the directory exists, or create it
    os.makedirs(os.path.dirname(save_path), exist_ok=True)

    # Log the query details
    logging.info(f"Fetching {server} DOIs for query: {query} ({from_date} → {to_date})")

    all_dois = []  # List to store all fetched DOIs
    cursor = 0  # Keeps track of the starting index for paginated results

    # Loop until we fetch the desired number of DOIs
    while len(all_dois) < max_results:
        # Construct the API URL for the current page
        url = SEARCH_URL.format(
            server=server,
            from_date=from_date,
            to_date=to_date,
            query=query.replace(" ", "+"),  # Replace spaces with '+' for URL encoding
            cursor=cursor,  # Start index for this page
            rows=rows,  # Number of results per page
        )

        logging.info(f"Fetching page starting at {cursor}: {url}")

        try:
            # Make a GET request to the API with a 30-second timeout
            r = requests.get(url, timeout=30)
            r.raise_for_status()  # Raise an error if the HTTP request failed
            data = r.json()  # Parse the response as JSON
        except Exception as e:
            # Log the error and break the loop if request fails
            logging.error(f"Request failed: {e}")
            break

        # Extract the "collection" field from the response (list of articles)
        collection = data.get("collection", [])
        if not collection:
            # No more results available
            logging.info("No more results.")
            break

        # Loop through each item in the collection and extract DOI
        for item in collection:
            doi = item.get("doi")
            if doi:
                all_dois.append(doi)  # Add DOI to the list if it exists

        cursor += rows  # Move cursor to next page

    # Save all collected DOIs to the specified file
    with open(save_path, "w", encoding="utf-8") as f:
        for doi in all_dois:
            f.write(f"{doi}\n")  # One DOI per line

    # Log completion and total number of DOIs saved
    logging.info(f"Saved {len(all_dois)} DOIs {save_path}")
