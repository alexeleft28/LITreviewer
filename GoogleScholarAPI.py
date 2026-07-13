import os
import re
import requests
import json
import serpapi
import random
import time


# Downloads PDFs and saves to a chosen file path, includes error handling and headers
def download_pdf(pdf_url, save_path):
  try:
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Referer": "https://scholar.google.com/"
    }
    response = requests.get(pdf_url, headers=headers, stream=True, timeout=30)

    # Successful download
    if response.status_code == 200:
      with open(save_path, 'wb') as f:
        for chunk in response.iter_content(1024):
          f.write(chunk)
      print(f"Downloaded: {save_path}")

    # Permission denieed
    elif response.status_code == 403:
      print(f"Access denied to PDF URL: {pdf_url}. Status code: {response.status_code}")

    # Other HTTP failures
    else:
      print(f"Failed to download PDF from {pdf_url}: Status code {response.status_code}")

  # General catch for connection or I/O errors
  except Exception as e:
    print(f"Error downloading PDF from {pdf_url}: {e}")

# Uses SerpAPI through Google Scholar to search based on given parameters,
# parse results for PDF links, download available PDFs, and save results to JSONL files

def search_and_download_pdfs(ID, query, api_key, min_year, max_year, num_pages, save_dir, start_page=1):
    # Check if directory exists
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)

    params = {
        "engine": "google_scholar",
        "q": query,
        "api_key": api_key,
        "hl": "en",
        "as_ylo": min_year,
        "as_yhi": max_year,
        "start": (start_page - 1) * 10
    }

    # Loops through pages of search results
    client = serpapi.Client(api_key=api_key)

    for page in range(start_page, start_page + num_pages):
        params["start"] = (page - 1) * 10

        results = client.search(params)
        results = results.as_dict()

        if "organic_results" not in results:
            print(f"No results returned for {query}")
            continue

        json_path = os.path.join(
            save_dir,
            f"{ID}_search_page_{page}.json"
        )

        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=4)

        # Extract and iterate through organic search results
        for result in results.get('organic_results', []):
            title = result.get('title')
            resources = result.get('resources', [])

            # Debugging: Print the resources field to see if PDF link exists
            print(f"Resources for article '{title}': {resources}")

            pdf_link = None
            if isinstance(resources, list):
                for resource in resources:
                  if resource.get('file_format') == 'PDF':
                    pdf_link = resource.get('link')
                    break

            if pdf_link:
                try:
                    safe_title = "".join(c if c.isalnum() else "_" for c in title)[:150]
                    save_path = os.path.join(
                        save_dir,
                        f"{ID}_{safe_title}.pdf")
                    download_pdf(pdf_link, save_path)
                except Exception as e:
                    print(f"PDF download error: {e}")
            else:
                print(f"No PDF link found for article: {title}")

    # Add random sleep time to reduce risk of throttling
    sleep_time = random.uniform(5, 15)  # Random delay between 5 to 15 seconds
    print(f"Sleeping for {sleep_time:.2f} seconds before the next request...")
    time.sleep(sleep_time)

################################################################################
Drug_Protein_InputData = []

# Load input TSV
with open(r'ExampleTargetsInputFile.tsv', 'r', encoding='utf-8') as f:
    lines = f.read().strip().split('\t')
for line in lines:
    StrippedInputForGetCompound = line.split('\n')
    for i in StrippedInputForGetCompound:
        Drug_Protein_InputData.append(i)

# Create lists for IDs and names
ID = [Drug_Protein_InputData[i] for i in range(0, len(Drug_Protein_InputData), 2)]
Name = [Drug_Protein_InputData[i] for i in range(1, len(Drug_Protein_InputData), 2)]

# Clean/sanitize protein names and implement character limit
CleanNames = []
for name in Name:
    # Remove underscores
    name = name.replace('_', ' ')
    # Remove quotation marks
    name = name.replace('"', '').replace("'", "")
    # Strip first name if multiple are present
    name = name.split('(')[0].strip()
    # Strip whitespace and punctuation
    name = re.sub(r'\s+', ' ', name).strip().rstrip('.')
    CleanNames.append(name)

def sanitize_filename(s, max_length=200):
    """Make filenames OS-safe and not overly long."""
    s = re.sub(r'[\\/*?:"<>|]', " ", s)
    return s[:max_length]

SanitizedFileNames = [sanitize_filename(name, max_length=200) for name in CleanNames]

for ID, Name in zip(ID, SanitizedFileNames):
    query = 'Acute myeloid leukemia and %s' % Name
    api_key = 'GOOGLE_SCHOLAR_API_KEY'
    min_year = 2015
    max_year = 2025
    num_pages = 1
    save_dir = r'Output\GoogleScholarFiles'
    start_page = 1
    search_and_download_pdfs(ID, query, api_key, min_year, max_year, num_pages, save_dir, start_page)
