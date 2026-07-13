import json
import clarivate.wos_starter.client  # Clarivate Web of Science Starter client library
from clarivate.wos_starter.client.rest import ApiException  # Exception handling for API calls


def clarivate_wos_api_to_doi(api_key, query, db, limit, page, sort_field, output_file_json, output_file_dois):
    """
    Query Clarivate Web of Science Starter API, save results as JSON, and extract DOIs.

    :param api_key: Clarivate API key
    :param query: Search query string
    :param db: Database to query (e.g., "WOS")
    :param limit: Maximum number of records to fetch per request
    :param page: Page number for pagination
    :param sort_field: Field to sort results by
    :param output_file_json: Path to save API JSON response
    :param output_file_dois: Path to save extracted DOIs
    """

    # Configure API client with host and API key
    configuration = clarivate.wos_starter.client.Configuration(
        host="https://api.clarivate.com/apis/wos-starter/v1"  # Use HTTPS
    )
    configuration.api_key['ClarivateApiKeyAuth'] = api_key

    # Create API client context
    with clarivate.wos_starter.client.ApiClient(configuration) as api_client:
        api_instance = clarivate.wos_starter.client.DocumentsApi(api_client)  # Initialize Documents API
        try:
            # Make API request to fetch documents
            api_response = api_instance.documents_get(
                q=query, db=db, limit=limit, page=page, sort_field=sort_field
            )
            output_data = api_response.to_dict()  # Convert response to Python dictionary

            # Save API response as JSON
            with open(output_file_json, 'w') as json_output:
                json.dump(output_data, json_output, indent=4)
            print(f"API data saved to {output_file_json}.")

        except ApiException as e:
            print(f"Exception when calling DocumentsApi->documents_get: {e}")
            return

    # Define function to extract DOIs from JSON data
    def extract_dois(json_data):
        dois = []
        if "hits" in json_data:
            for record in json_data["hits"]:
                identifiers = record.get("identifiers", {})  # Extract identifiers dict
                doi = identifiers.get("doi")  # Extract DOI if available
                if doi:
                    dois.append(doi)
        return dois

    # Read saved JSON and write DOIs to output file
    with open(output_file_json, "r") as infile, open(output_file_dois, "w") as outfile:
        json_data = json.load(infile)
        dois = extract_dois(json_data)
        for doi in dois:
            outfile.write(doi + "\n")  # One DOI per line

    print(f"DOI extraction completed. DOIs saved to {output_file_dois}.")
