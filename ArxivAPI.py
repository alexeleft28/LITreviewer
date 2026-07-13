import requests
import feedparser  # Parses RSS/Atom feeds, used for arXiv API responses
import json
import logging
import os
from datetime import datetime
import time


GLOBAL_LAST_CALL = 0
GLOBAL_DELAY = 40

def fetch_arxiv_dois(query, output_dir, output_filename, max_results=20, page_size=10, start_year=None, end_year=None):
    """
    Fetch DOIs (or arXiv IDs if no DOI exists) from arXiv API.
    Filters results by publication year if specified.
    Saves results into a JSONL file.

    Args:
        query (str): Search query string.
        output_dir (str): Directory to save the JSONL output file.
        max_results (int, optional): Maximum number of results to fetch (default = 100).
        page_size (int, optional): Number of results per API request (default = 50).
        start_year (int, optional): Minimum publication year to include.
        end_year (int, optional): Maximum publication year to include.
    """

    global GLOBAL_LAST_CALL
    time.sleep(20)

    # Ensure the output directory exists
    os.makedirs(output_dir, exist_ok=True)

    # Build the output file path
    output_file = os.path.join(output_dir, output_filename)

    base_url = "https://export.arxiv.org/api/query"

    all_results = []  # List to store fetched DOIs/arXiv IDs
    start = 0  # Starting index for pagination
    fetched_total = 0  # Counter for total results fetched

    # Loop until max_results is reached
    while fetched_total < max_results:
        remaining = max_results - fetched_total
        request_size = min(page_size, remaining)  # Ensure we don't fetch more than remaining

        # Set query parameters for the API request
        params = {
            "search_query": f"all:{query}",  # Search all fields
            "start": start,  # Start index for pagination
            "max_results": request_size,  # Number of results in this request
            "sortBy": "lastUpdatedDate",  # Sort by last updated date
            "sortOrder": "descending"  # Most recent first
        }

        for attempt in range(5):
            try:
                elapsed = time.time() - GLOBAL_LAST_CALL
                if elapsed < GLOBAL_DELAY:
                    time.sleep(GLOBAL_DELAY - elapsed)

                try:
                    response = requests.get(base_url, params=params, timeout=90)
                except:
                    time.sleep(60)
                    continue

                req = requests.Request(
                    "GET",
                    base_url,
                    params=params
                ).prepare()

                print(req.url)

                GLOBAL_LAST_CALL = time.time()

                if response.status_code == 429:
                    logging.warning("429 → sleeping 180s")
                    time.sleep(180)
                    continue

                if response.status_code == 503:
                    logging.warning("503 → sleeping 180s")
                    time.sleep(180)
                    continue

                if response.status_code != 200:
                    logging.error(f"Hard failure: {response.status_code}")
                    return

            except requests.exceptions.Timeout:
                wait = 60 * (attempt + 1)
                logging.warning(f"Timeout → retry in {wait}s")
                time.sleep(wait)

        else:
            logging.error("Failed after retries")
            return

        # Parse API response using feedparser
        feed = feedparser.parse(response.text)
        entries = feed.entries

        if not entries:
            logging.warning("Empty page returned (could be rate limit artifact). Retrying once...")
            time.sleep(30)
            continue

        # Process each entry
        for entry in entries:
            # Extract publication year from 'published' field
            pub_date = entry.get("published", "")
            pub_year = None
            if pub_date:
                try:
                    pub_year = datetime.strptime(pub_date, "%Y-%m-%dT%H:%M:%SZ").year
                except Exception:
                    pass

            # Skip entries outside the specified year range
            if start_year and pub_year and pub_year < start_year:
                continue
            if end_year and pub_year and pub_year > end_year:
                continue

            # Extract DOI from entry links, fallback to arXiv ID if DOI not found
            doi = None
            for link in entry.get("links", []):
                if "title" in link and link["title"].lower() == "doi":
                    doi = link["href"]
                    break
            if not doi:
                doi = entry.get("id")  # Use arXiv ID as fallback

            all_results.append({"doi": doi, "year": pub_year})
            fetched_total += 1

            if fetched_total >= max_results:
                break

        start += request_size  # Move to next page of results

    # Save all collected DOIs/arXiv IDs to JSONL file
    with open(output_file, "w", encoding="utf-8") as f:
        for item in all_results:
            f.write(json.dumps(item) + "\n")  # One JSON object per line

    logging.info(f"Saved {len(all_results)} arXiv DOIs {output_file}")
