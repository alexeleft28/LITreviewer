import requests
import pandas as pd
import re


def semantic_scholar_api_to_doi(api_url, api_key, query, api_output_file, doi_output_file):
    """
    This function calls the Semantic Scholar API, saves the result,
    and extracts DOIs from the result.

    :param api_url: The Semantic Scholar API URL.
    :param api_key: The API key for authorization.
    :param query: The search query string.
    :param api_output_file: The file path to save the API output.
    :param doi_output_file: The file path to save the extracted DOIs.
    """

    # Step 1: Define headers with the API key for authorization
    headers = {'x-api-key': api_key}

    # Step 2: Set query parameters for the API request
    query_params = {
        'query': query,
        'fields': 'externalIds,openAccessPdf,publicationDate'  # Specify fields to return
    }

    # Step 3: Send the GET request to the Semantic Scholar API
    response = requests.get(api_url, params=query_params, headers=headers)

    # Step 4: Check if the request was successful
    if response.status_code == 200:
        response_data = response.json()
        # Save the API response data to a tab-delimited CSV file
        pd.DataFrame([response_data]).to_csv(api_output_file, index=True, header=False, sep='\t')
        print(f"API data saved to {api_output_file}.")
    else:
        print(f"API request failed with status code {response.status_code}: {response.text}")
        return

    # Step 5: Define a helper function to extract DOIs using regex
    def extract_dois(line):
        # Regular expression to find all DOIs in the response
        doi_pattern = r"'DOI':\s*'([^']*)'"
        return re.findall(doi_pattern, line)

    # Step 6: Read saved API output and extract DOIs line by line
    with open(api_output_file, 'r') as infile, open(doi_output_file, 'w') as outfile:
        for line in infile:
            dois = extract_dois(line)
            if dois:
                for doi in dois:
                    outfile.write(doi + '\n')  # Save each DOI on a separate line

    print(f"DOI extraction completed. DOIs saved to {doi_output_file}.")
