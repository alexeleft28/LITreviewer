import requests
import json


def SpringerLink_api_to_doi(query, api_key, api_output_file, doi_output_file, max_pages=5, page_size=10):
    """
    Query SpringerLink API, save JSON output, and extract DOIs.

    :param query: Search query (string)
    :param api_key: SpringerLink API key
    :param api_output_file: Path to save combined API responses
    :param doi_output_file: Path to save extracted DOIs
    :param max_pages: Number of pages to retrieve (default=5)
    :param page_size: Number of results per page (default=10)
    """

    all_results = []  # List to store all API responses
    all_dois = []  # List to store extracted DOIs

    # Loop over pages
    for page in range(max_pages):
        start_index = page * page_size + 1  # Springer pagination starts at 1

        # Build API URL with query parameters
        api_url = (
            f"https://api.springernature.com/meta/v2/json"
            f"?api_key={api_key}"
            f"&q={query}"
            f"&s={start_index}"  # Starting index for this page
            f"&p={page_size}"  # Number of results per page
        )

        # Send GET request to SpringerLink API
        response = requests.get(api_url)
        if response.status_code == 200:
            response_data = response.json()
            all_results.append(response_data)

            # Extract DOIs from the JSON object
            records = response_data.get("records", [])
            for rec in records:
                doi = rec.get("doi")  # Extract DOI if available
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
