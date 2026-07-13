import json
import time
import random
import requests
from playwright.sync_api import sync_playwright
import os
import re


# Extract DOI from a webpage by checking multiple possible locations
def extract_doi(page):
    """Tries to find DOI link or metadata in a web page."""

    # Look for hyperlink starting with 'https://doi.org/'
    doi_element = page.query_selector("a[href^='https://doi.org/']")
    if doi_element:
        return doi_element.get_attribute("href").replace("https://doi.org/", "")

    # Check for DOI in meta tag
    meta_doi = page.evaluate("() => document.querySelector('meta[name=citation_doi]')?.content")
    if meta_doi:
        return meta_doi

    # Search entire page text for 'doi.org/' pattern
    page_text = page.inner_text("body")
    if "doi.org/" in page_text:
        start_idx = page_text.find("doi.org/") + len("doi.org/")
        end_idx = start_idx + 50
        return page_text[start_idx:end_idx].split()[0].strip()

    return "Not Found"


# Main function: open each paper link and extract DOI
def scrape_dois(input_json_path, output_jsonl_path, delay=5):
    # Load search results JSON
    with open(input_json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Extract titles and links
    papers = []
    for result in data.get("organic_results", []):
        link = result.get("link", "Not Found")
        papers.append({
            "title": result["title"],
            "link": link,
            "DOI": "Not Found"
        })

    results = []

    # Launch Playwright browser
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)  # show browser for debugging
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
        )

        # Loop through all papers
        for paper in papers:
            title, link = paper["title"], paper["link"]
            result = {"title": title, "link": link, "DOI": "Not Found"}

            # Skip if link is missing
            if link != "Not Found":
                try:
                    time.sleep(delay)  # wait before visiting new site
                    page = context.new_page()
                    page.goto(link, timeout=60000)  # open the link

                    time.sleep(delay)  # wait for content to fully load
                    doi = extract_doi(page)
                    print(f" DOI for '{title}': {doi}")
                    result["DOI"] = doi

                    page.close()

                except Exception as e:
                    print(f" Error processing '{title}': {str(e)}")
                    result["DOI"] = f"Error: {str(e)}"

            else:
                print(f" No link found for '{title}'. Skipping DOI extraction.")

            results.append(result)

        browser.close()

    # Save results as JSONL (one JSON object per line)
    with open(output_jsonl_path, "w", encoding="utf-8") as f:
        for entry in results:
            f.write(json.dumps(entry) + "\n")

    print(f"\n Scraping completed. Results saved to {output_jsonl_path}")


# Extract only valid DOIs and save them separately
def save_dois_only(jsonl_file, output_doi_file):
    """Saves only valid DOI strings to a new file."""
    dois = []

    # Read JSONL results
    with open(jsonl_file, "r", encoding="utf-8") as f:
        for line in f:
            entry = json.loads(line)
            doi = entry.get("DOI", "").strip()
            if doi and doi.lower() != "not found" and not doi.startswith("Error"):
                dois.append(doi)

    # Save filtered list
    with open(output_doi_file, "w", encoding="utf-8") as f:
        json.dump(dois, f, indent=4)

    print(f" DOIs saved to {output_doi_file}")


# Combine multiple DOI JSON files into one unique list
def merge_json_files(file_paths, output_file):
    merged_dois = set()  # store unique DOIs

    for path in file_paths:
        # Skip missing files
        if os.path.exists(path):
            print(f"Reading file: {path}")
            with open(path, 'r', encoding='utf-8') as file:
                try:
                    data = json.load(file)
                    if isinstance(data, list):
                        merged_dois.update(data)
                    else:
                        print(f"Unexpected data format in {path}, skipping...")
                except json.JSONDecodeError as e:
                    print(f"Error reading {path}: {e}")
        else:
            print(f"File not found: {path}")

    # Save combined unique DOIs
    if merged_dois:
        print(f"Writing {len(merged_dois)} DOIs to output file: {output_file}")
        with open(output_file, 'w', encoding='utf-8') as outfile:
            for doi in sorted(merged_dois):
                outfile.write(doi + '\n')
    else:
        print("No valid DOIs found. Skipping output.")


##########################################################################################################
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
    INPUT_FILE = r'Output\GoogleScholarFiles\%s_search_page_1.json' %ID
    OUTPUT_FILE = r"Output\GoogleScholarFiles\%s_extracted_dois1.json" %ID
    scrape_dois(INPUT_FILE, OUTPUT_FILE)
    # Introduce a delay between API requests
    sleep_time = random.uniform(5, 15)  # Random delay between 5 to 15 seconds
    print(f"Sleeping for {sleep_time:.2f} seconds before the next request...")
    time.sleep(sleep_time)


    EXTRACTED_OUTPUT_FILE = r"Output\GoogleScholarFiles\%s_extracted_dois1.json" %ID
    DOI_OUTPUT_FILE = r"Output\GoogleScholarFiles\%s_Output_extracted_dois1.json" %ID
    save_dois_only(EXTRACTED_OUTPUT_FILE, DOI_OUTPUT_FILE)


    path = r'Output\GoogleScholarFiles'
    file_paths = [f'{path}/{ID}_Output_extracted_dois1.json']
    # USE ABOVE FOR SINGLE PAGE, USE BELOW FOR MULTIPLE PAGES
    # file_paths = [
    #     f'{path}/{ID}_Output_extracted_dois1.json',
    #     f'{path}/{ID}_Output_extracted_dois2.json'
    output_file = fr'Output\DOIfiles\{Name}\{ID}_GoogleScholarDOIs.jsonl'
    # Debugging prints
    print(f"\nChecking alternate format for drug: {ID}")
    print(f"File paths: {file_paths}")
    print(f"Output file: {output_file}")
    if all(os.path.exists(fp) for fp in file_paths):  # Check if both files exist
        merge_json_files(file_paths, output_file)
    else:
        print("One or more files are missing for Format 2. Skipping...")
    # Clear file_paths before next iteration
    file_paths.clear()
