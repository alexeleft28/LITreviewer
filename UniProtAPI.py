import requests
import json
import time
from datetime import datetime
from pathlib import Path


# UniProt (curated) DOI fetch
def fetch_uniprot_curated_dois(uniprot_id):
    url = f"https://rest.uniprot.org/uniprotkb/{uniprot_id}"
    resp = requests.get(url, params={"format": "json"})
    if not resp.ok:
        print(f"UniProt error {resp.status_code} for {uniprot_id}")
        return []

    data = resp.json()
    results = []
    for ref in data.get("references", []):
        cit = ref.get("citation", {})

        pub_date = cit.get("publicationDate", "")
        title = cit.get("title", "") or ""
        journal = cit.get("journal", "") or ""

        doi = None
        for db in cit.get("citationCrossReferences", []):
            if db.get("database") == "DOI":
                doi = db.get("id")
                break

        if doi:
            results.append({
                "uniprot_id": uniprot_id,
                "source": "UniProt",
                "doi": doi,
                "title": title,
                "journal": journal,
                "publicationDate": pub_date
            })
    return results


# Europe PMC (text-mined) DOI fetch
def fetch_europepmc_dois(uniprot_id):
    dois = []
    cursor_mark = "*"
    base_url = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
    query = f'"{uniprot_id}"'  # exact accession mention

    while True:
        params = {
            "query": query,
            "format": "json",
            "pageSize": 1000,
            "cursorMark": cursor_mark
        }
        r = requests.get(base_url, params=params)
        if not r.ok:
            print(f"EuropePMC error {r.status_code} for {uniprot_id}")
            break

        data = r.json()
        results = data.get("resultList", {}).get("result", [])
        if not results:
            break

        for item in results:
            doi = item.get("doi")
            if not doi:
                continue
            title = item.get("title", "")
            abstract = item.get("abstractText", "")
            journal = item.get("journalTitle", "")
            pub_year = item.get("pubYear", "")

            dois.append({
                "uniprot_id": uniprot_id,
                "source": "EuropePMC",
                "doi": doi,
                "title": title,
                "journal": journal,
                "publicationDate": pub_year
            })

        next_cursor = data.get("nextCursorMark")
        if not next_cursor or next_cursor == cursor_mark:
            break
        cursor_mark = next_cursor
        time.sleep(0.2)

    return dois


# Merge, filter, and save
def filter_and_save(uniprot_id, records, keywords, from_year, to_year, save_dir):
    year_rejects = 0
    keyword_rejects = 0

    filtered = []
    for rec in records:
        year = None
        pub_date = rec.get("publicationDate", "")
        try:
            year = int(str(pub_date).split("-")[0])
        except Exception:
            pass

        # Year filter
        if from_year and year < from_year:
            year_rejects += 1
            continue

        if to_year and year > to_year:
            year_rejects += 1
            continue


        # Keyword filter
        if keywords:
            text = (
                    rec.get("title", "") +
                    " " +
                    rec.get("abstract", "") +
                    " " +
                    rec.get("journal", "")
            ).lower()

            if not any(k.lower() in text for k in keywords):
                keyword_rejects += 1

                if keyword_rejects <= 20:
                    print("KEYWORD REJECT:")
                    print(rec.get("title", ""))
                    print()

                continue

        filtered.append(rec)
        # filtered = records

    # Deduplicate by DOI

    print(
        f"{uniprot_id}: "
        f"{len(records)} records before filtering"
    )

    print(
        f"{uniprot_id}: "
        f"{len(filtered)} records after filtering"
    )

    print(f"{uniprot_id}: {year_rejects} year rejects")
    print(f"{uniprot_id}: {keyword_rejects} keyword rejects")
    print(f"{uniprot_id}: {len(filtered)} passed")

    unique_dois = sorted(set(r["doi"] for r in filtered if r.get("doi")))

    # Save per protein
    out_path = Path(save_dir) / f"UniProt_DOIs_{uniprot_id}.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        for doi in unique_dois:
            f.write(doi + "\n")

    print(f"Saved {len(unique_dois)} DOIs for {uniprot_id} {out_path}")
    return unique_dois


def UniprotPublications(uniprot_id, protein_name, keywords, from_year, to_year, save_dir):

    curated = fetch_uniprot_curated_dois(uniprot_id)

    print(
        f"{uniprot_id}: "
        f"{len(curated)} refs before filtering"
    )

    epmc = fetch_europepmc_dois(uniprot_id)

    combined = curated + epmc

    return filter_and_save(
        uniprot_id,
        combined,
        keywords,
        from_year,
        to_year,
        save_dir
    )
