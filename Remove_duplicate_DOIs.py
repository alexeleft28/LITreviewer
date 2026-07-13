import os
import pandas as pd
import json
import re

def remove_duplicate_DOIs(cwd, output_filename):
    """
    Remove duplicate DOIs from multiple files, clean them, and save them to a single output file.

    :param cwd: Directory path where DOI files are stored.
    :param output_filename: The output filename to store unique DOIs.
    """
    # Ensure the provided directory exists
    if not os.path.exists(cwd):
        raise FileNotFoundError(f"The directory {cwd} does not exist.")

    # Accesses folder that contains the DOI files
    file_paths = []
    DOIs = []

    # Walk through the directory and get all file paths
    for folder, subs, files in os.walk(cwd):
        for filename in files:
            file_paths.append(os.path.abspath(os.path.join(folder, filename)))

    # Read each file and extract DOIs
    for file in file_paths:
        # Open each file with ISO-8859-1 encoding to handle special characters
        with open(file, 'r', encoding='ISO-8859-1') as f:
            # Split the file contents by tab characters
            lines1 = f.read().strip().split('\t')

        # Process each line
        for line1 in lines1:
            # Split again by newline in case multiple DOIs are present per line
            SplitNum = line1.split('\n')

            # Clean and collect each DOI
            for i in SplitNum:

                cleaned_doi = i.strip().replace("\u00A0", "")

                if not cleaned_doi:
                    continue

                try:
                    record = json.loads(cleaned_doi)

                    if isinstance(record, dict) and "doi" in record:
                        DOIs.append(record["doi"].strip())

                    else:
                        DOIs.append(cleaned_doi)

                except json.JSONDecodeError:
                    DOIs.append(cleaned_doi)

    # Remove duplicates by converting the list to a set, then back to a list
    unique_DOIs = list(set(DOIs))

    # Create the full output file path
    output_path = os.path.join(cwd, output_filename)

    # Save unique DOIs to a tab-separated file (TSV)
    with open(output_path, "w", encoding="utf-8") as out:

        for doi in sorted(unique_DOIs):
            out.write(doi + "\n")

    # Print confirmation message
    print(f"Unique DOIs saved to {output_path}")

############################################################################

# Empty list for compound names — populate this with your compounds of interest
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
    cwd = r'Output\DOIfiles\%s' % Name
    output_filename = r'Output\UniqueDOIs\%s_UniqueDOIs.jsonl' % ID
    remove_duplicate_DOIs(cwd, output_filename)
