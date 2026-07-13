import time
import random
import re

from ScopusAPI import scopus_api_to_doi
from ScienceDirectAPI import ScienceDirect_api_to_doi
from SpringerLinkAPI import SpringerLink_api_to_doi
from SemanticScholarAPI import semantic_scholar_api_to_doi
from ClarivateWebOfScienceAPI import clarivate_wos_api_to_doi

from BioRxivAPI import fetch_biorxiv_dois
from MedRxivAPI import fetch_medrxiv_dois
from BioMedCentralAPI import fetch_bmc_dois
from ArxivAPI import fetch_arxiv_dois
from PubMedCentralAPI import fetch_pmc_dois
from PubMedAPI import fetch_pubmed_dois

from UniProtAPI import UniprotPublications as UniProtScraper


def Mass_API_to_DOI(ID, Name):
    scopus_api_to_doi(
        api_key="SCOPUS_API_KEY",
        query=f"Acute myeloid leukemia AND {Name}",
        api_output_file=fr"Output\APIfiles\{ID}_ScopusAPIoutput.jsonl",
        doi_output_file=fr"Output\DOIfiles\{Name}\{ID}_ScopusOutput_dois.jsonl",
        max_pages=2,
        page_size=25,
        view="STANDARD",
        year=None
    )

    ScienceDirect_api_to_doi(
        query=f"Acute myeloid leukemia and {Name}",
        api_key="SCIENCE_DIRECT_API_KEY",
        api_output_file=fr"Output\APIfiles\APIfiles\{ID}_ScienceDirectAPIoutput.jsonl",
        doi_output_file=fr"Output\DOIfiles\{Name}\{ID}_ScienceDirectOutput_dois.jsonl",
        max_pages=2,
        page_size=25
    )

    SpringerLink_api_to_doi(
        query=f"Acute myeloid leukemia and {Name}",
        api_key="SPRINGER_LINK_API_KEY",
        api_output_file=fr"Output\APIfiles\{ID}_SpringerLinkAPIoutput.jsonl",
        doi_output_file=fr"Output\DOIfiles\{Name}\{ID}_SpringerLinkOutput_dois.jsonl",
        max_pages=2,
        page_size=10
    )

    semantic_scholar_api_to_doi(
        'https://api.semanticscholar.org/graph/v1/paper/search',
        'SEMANTIC_SCHOLAR_API_KEY',
        {'query': f'Acute myeloid leukemia and {Name}'},
        fr'Output\APIfiles\{ID}_SemanticScholarAPIoutput.jsonl',
        fr'Output\DOIfiles\{Name}\{ID}_SemanticScholarOutput_dois.jsonl'
    )

    clarivate_wos_api_to_doi(
        'CLARIVATE WEB OF SCIENCE API KEY',
        f'TS=("Acute myeloid leukemia") AND TS=("{Name}")',
        'WOS', 10, 1, 'LD+D',
        fr'Output\APIfiles\{ID}_ClarivateWebOfScienceAPIoutput.jsonl',
        fr'Output\DOIfiles\{Name}\{ID}_ClarivateWebOfScienceOutput_dois.jsonl'
    )


def DoiToAPIPrePrints(ID, Name):
    fetch_biorxiv_dois(
        query=f"Acute myeloid leukemia and {Name}",
        save_path=fr"Output\DOIfiles\{Name}\BioRxiv_DOIs_{ID}.jsonl",
        from_date="2015-01-01",
        to_date="2025-12-31",
        max_results=100,
        rows=100,
        server="biorxiv"
    )
    fetch_medrxiv_dois(
        query=f"Acute myeloid leukemia and {Name}",
        save_path=fr"Output\DOIfiles\{Name}\MedRxiv_DOIs_{ID}.jsonl",
        from_date="2015-01-01",
        to_date="2025-12-31",
        max_results=100,
        rows=100,
        server="medrxiv"
    )
    fetch_arxiv_dois(
        query=f"Pancreatic cancer and {Name}",
        output_dir=rf"Output\DOIfiles",
        output_filename=rf"arxiv_DOIs_{ID}.jsonl",
        max_results=20,
        page_size=10,
        start_year=2015,
        end_year=2025
    )

def DoiToAPI(ID, Name):
    fetch_bmc_dois(
        query=f'"Acute myeloid leukemia" AND {Name}',
        from_year=2015,
        to_year=2025,
        api_key="BIOMED_CENTRAL_API_KEY",
        output_dir=rf"Output\DOIfiles\{Name}\BMC_DOIs_{ID}.jsonl",
        max_results=100,
        page_size=10,
    )
    fetch_pmc_dois(
        query=f"Acute myeloid leukemia and {Name}",
        max_results=100,
        out_file=fr"Output\DOIfiles\{Name}\PMC_DOIs_{ID}.jsonl",
        year_start=2015,
        year_end=2025
    )
    fetch_pubmed_dois(
        query=f"Acute myeloid leukemia and {Name}",
        max_results=100,
        out_file=fr"Output\DOIfiles\{Name}\PubMed_DOIs_{ID}.jsonl",
        year_start=2015,
        year_end=2025
    )

# Only for proteins, others are adaptable to drugs and proteins
def RunUniProt(ID, Name):
    disease_keywords = ["AML",
    "Acute myeloid leukemia",
    "acute myeloid",
    "Acute myelogenous leukemia",
    "Acute myelogenous"]
    pathway_keywords = ["PI3K", "Akt", "mTOR", "Jak", "STAT"]
    target_keywords = ["MYC", "CDK4", "MMP9"]
    UniProtScraper(
        ID,
        Name,
        keywords= disease_keywords + pathway_keywords + target_keywords,
        from_year=2015,
        to_year=2025,
        save_dir=fr"Output\DOIfiles\{Name}\UniProt_DOIs_{ID}.jsonl"
    )

########################################################################################################################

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
    sleep_time = random.uniform(20, 40)
    print(f"Sleeping for {sleep_time:.2f} seconds before the next request...")
    time.sleep(sleep_time)
    Mass_API_to_DOI(ID, Name)
    DoiToAPIPrePrints(ID, Name)
    DoiToAPI(ID, Name)
    RunUniProt(ID, Name)
