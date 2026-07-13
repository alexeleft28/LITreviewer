import requests
import json


def scopus_api_to_doi(api_key, query, api_output_file, doi_output_file, max_pages=5, page_size=25, view="STANDARD", year=None):
    """
    Query Scopus API, save JSON output, and extract DOIs.

    :param api_key: Scopus API key (string)
    :param query: Search query (string)
    :param api_output_file: Path to save combined API responses
    :param doi_output_file: Path to save extracted DOIs
    :param max_pages: Number of pages to retrieve (default=5)
    :param page_size: Number of results per page (default=25, max=25 for Scopus)
    :param view: View level (STANDARD or COMPLETE)
    :param year: Restrict search to a specific year (optional)
    """

    all_results = []  # List to store all API responses
    all_dois = []  # List to store extracted DOIs

    base_url = "https://api.elsevier.com/content/search/scopus"  # Scopus search API endpoint

    # Loop over pages
    for page in range(max_pages):
        start_index = page * page_size  # Calculate starting index for pagination

        # Set request parameters
        params = {
            "query": query,  # Search query
            "count": page_size,  # Number of results per page
            "start": start_index,  # Start index for this page
            "view": view  # View type: STANDARD or COMPLETE
        }
        if year:
            params["date"] = str(year)  # Filter by year if specified

        # Set request headers including API key
        headers = {
            "X-ELS-APIKey": api_key,
            "Accept": "application/json"
        }

        # Send GET request to Scopus API
        response = requests.get(base_url, headers=headers, params=params)

        if response.status_code == 200:
            # Parse JSON response
            response_data = response.json()
            all_results.append(response_data)

            # Extract entries from response
            entries = response_data.get("search-results", {}).get("entry", [])
            for rec in entries:
                doi = rec.get("prism:doi")  # Extract DOI if available
                if doi:
                    all_dois.append(doi)
        else:
            # Log failed requests and stop further paging
            print(f"Request failed at page {page+1} with status code {response.status_code}: {response.text}")
            break

    # Save all API responses to JSON file
    with open(api_output_file, "w", encoding="utf-8") as outfile:
        json.dump(all_results, outfile, ensure_ascii=False, indent=4)
    print(f"API data saved to {api_output_file}.")

    # Save extracted DOIs to plain-text file (one DOI per line)
    with open(doi_output_file, "w", encoding="utf-8") as outfile:
        for doi in all_dois:
            outfile.write(doi + "\n")
    print(f"DOI extraction completed. {len(all_dois)} DOIs saved to {doi_output_file}.")
