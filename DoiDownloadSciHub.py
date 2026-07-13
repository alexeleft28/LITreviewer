import os
import time
import requests
import random
from bs4 import BeautifulSoup
import logging
import re
import json
from urllib.parse import urljoin
from collections import defaultdict
from datetime import datetime


# Configures Python's logging system to output timestamps, log levels, and messages.
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


# List of Sci-Hub mirror sites
scihub_mirrors = [
    "https://sci-hub.ru/",
    "https://sci-hub.st/",
    "https://sci-hub.ee/",
    "https://sci-hub.red/",
    "https://sci-hub.box/",
    "https://sci-hub.ren/"
]

DEBUG = False

# Standard browser headers to prevent blocks from Sci-Hub servers
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                  'AppleWebKit/537.36 (KHTML, like Gecko) '
                  'Chrome/91.0.4472.124 Safari/537.36'
}

doi_counter = 0
mirror_cooldowns = {}

def download_pdf(session, pdf_url, file_path):
    """
    Downloads a single PDF from a given URL.

    :param pdf_url: Direct link to the PDF file.
    :param file_path: Destination path where the PDF will be saved.
    :return: True if successful, False otherwise.
    """

    response = session.get(
        pdf_url,
        stream=True,
        headers={
            **headers,
            "Referer": "https://sci-hub.ru/"
        },
        timeout=(10, 30)
    )

    print("Downloading from:", pdf_url)
    print("PDF status:", response.status_code)

    if response.status_code != 200:
        logging.error(
            f"PDF request returned {response.status_code}"
        )
        return False

    chunks = response.iter_content(chunk_size=8192)

    try:
        first_chunk = next(chunks)

    except StopIteration:
        logging.error("Empty response")
        return False

    print(
        "PDF content type:",
        response.headers.get("content-type")
    )

    print(
        "Final PDF URL:",
        response.url
    )

    if b"%PDF" not in first_chunk[:1024]:
        logging.error(
            f"Response is not a PDF: {pdf_url}"
        )
        return False

    with open(file_path, "wb") as f:

        f.write(first_chunk)

        for chunk in chunks:

            if chunk:
                f.write(chunk)

    logging.info(f"Saved PDF -> {file_path}")

    return True


def download_pdfs_from_dois(file_name, save_path, max_retries=3, delay=5):
    """
    Downloads PDFs for a list of DOIs using Sci-Hub mirrors.

    :param file_name: File containing one DOI per line.
    :param save_path: Directory path to save the downloaded PDFs.
    :param max_retries: Number of retries per DOI (in case of failures).
    :param delay: Delay (in seconds) between requests to reduce rate-limiting risk.
    """

    prefix_total = defaultdict(int)
    prefix_success = defaultdict(int)

    global doi_counter
    # Load and clean DOIs
    cleaned_dois = []

    session = requests.Session()
    session.headers.update(headers)

    # Create directory for saving PDFs if not existing
    if not os.path.exists(save_path):
        os.makedirs(save_path)

    missing_dois = set()
    failed_dois = set()
    ddos_dois = set()
    proxy_dois = set()

    downloaded_count = 0
    missing_count = 0
    failed_count = 0
    ddos_count = 0
    proxy_count = 0

    with open(file_name, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()

            if not line:
                continue

            try:
                record = json.loads(line)

                doi = record.get("doi")

                if doi:
                    cleaned_dois.append(doi.strip())

            except json.JSONDecodeError:
                cleaned_dois.append(line)

    #TODO:
    # Use this for testing, comment out for full runs
    cleaned_dois = cleaned_dois[:50]

    # Iterate through DOIs
    for doi in cleaned_dois:

        prefix = doi.split("/")[0]

        prefix_total[prefix] += 1

        doi_counter += 1

        if doi_counter % 25 == 0:
            logging.info(
                f"Refreshing session after {doi_counter} DOIs"
            )

            session.close()

            session = requests.Session()
            session.headers.update(headers)

            wait = random.uniform(60, 180)

            logging.info(
                f"Sleeping {wait:.1f}s"
            )

            time.sleep(wait)

        sleep_time = random.uniform(5, 15)
        print(f"Waiting {sleep_time:.1f}s before DOI request")
        time.sleep(sleep_time)

        success = False
        attempts = 0
        article_missing = False

        while not success and attempts < max_retries:
            print("ATTEMPTS =", attempts)
            for base_url in scihub_mirrors:
                try:
                    logging.info(f"Processing DOI: {doi} (Attempt {attempts + 1}/{max_retries}) on {base_url}")

                    if (
                            base_url in mirror_cooldowns
                            and time.time() < mirror_cooldowns[base_url]
                    ):
                        logging.info(
                            f"Skipping cooled-down mirror: {base_url}"
                        )
                        continue

                    # Request Sci-Hub home page (to locate form)
                    response = session.get(base_url, timeout=30)
                    soup = BeautifulSoup(response.content, 'html.parser')
                    title = soup.title.get_text() if soup.title else "NO TITLE"
                    print("PAGE TITLE:", title)

                    form = soup.find('form')
                    if not form:

                        if "ddos" in title.lower():
                            ddos_count += 1
                            ddos_dois.add(doi)

                            mirror_cooldowns[base_url] = (
                                    time.time() + 3600
                            )

                            logging.warning(
                                f"{base_url} blocked by DDoS-Guard"
                            )

                        break

                    # Construct full URL for DOI submission
                    action_url = form['action']
                    logging.info(f"Form action URL: {action_url}")
                    full_url = urljoin(base_url, action_url)

                    # # Submit DOI to Sci-Hub
                    response = session.post(
                        full_url,
                        data={'request': doi},
                        headers=headers,
                        timeout=(15, 30)
                    )

                    content_type = response.headers.get(
                        "content-type",
                        ""
                    ).lower()

                    if "text/html" in content_type:

                        if "ddos" in response.text.lower():
                            ddos_count += 1
                            ddos_dois.add(doi)
                            logging.warning(
                                "DDoS-Guard page detected"
                            )
                            mirror_cooldowns[base_url] = (
                                    time.time() + 3600
                            )
                            break

                    soup = BeautifulSoup(response.content, "html.parser")

                    if DEBUG:
                        with open("article_page.html", "w", encoding="utf-8") as f:
                            f.write(response.text)

                        with open("debug_scihub.html", "w", encoding="utf-8") as f:
                            f.write(response.text)

                    print(response.url)
                    print(response.status_code)

                    pdf_url = None

                    meta_pdf = soup.find(
                        "meta",
                        attrs={"name": "citation_pdf_url"}
                    )

                    if meta_pdf:
                        pdf_url = meta_pdf.get("content")

                    download_div = soup.find("div", class_="download")

                    if download_div:
                        print(download_div)

                    title_text = soup.title.get_text().lower() if soup.title else ""
                    if "ddos-guard" in title_text:

                        ddos_count += 1
                        ddos_dois.add(doi)

                        mirror_cooldowns[base_url] = (
                                time.time() + 3600
                        )

                        wait = random.uniform(
                            300,
                            900
                        )

                        logging.warning(
                            f"DDoS block detected. Sleeping {wait:.1f}s"
                        )

                        time.sleep(wait)

                        break

                    if "робота" in title_text:
                        logging.warning("CAPTCHA encountered")
                        break
                    page_title = soup.title.get_text().lower() if soup.title else ""

                    print("TITLE CHECK:", page_title)

                    title_text = soup.title.get_text().lower() if soup.title else ""

                    if (
                            "article not found" in title_text or
                            "статья отсутствует" in title_text
                            or "отсутствует в базе" in title_text
                            or "статьи по запросу не найдены" in title_text
                            or "not available through sci-hub" in title_text
                    ):
                        article_missing = True
                        missing_count += 1
                        logging.info(
                            f"Missing article: {doi}"
                        )
                        print(
                            f"[Downloaded={downloaded_count}] "
                            f"[Missing={missing_count}] "
                            f"[Failed={failed_count}] "
                            f"[DDoS={ddos_count}]"
                        )
                        break

                    if "search proxy" in title_text:
                        proxy_count += 1
                        proxy_dois.add(doi)

                    if "проверка на робота" in title_text:
                        logging.error(f"CAPTCHA page encountered for DOI {doi}")
                        break

                    if "ddos-guard" in title_text:
                        logging.error(f"DDoS-Guard page encountered for DOI {doi}")
                        break

                    if (
                            "proxy search" in title_text
                            or "search proxy" in title_text
                    ):
                        logging.warning(
                            f"Proxy page encountered on {base_url}"
                        )
                        break

                    download_div = soup.find("div", class_="download")

                    if download_div:
                        a = download_div.find("a")
                        if a:
                            pdf_url = a.get("href")

                    if not pdf_url:
                        iframe = soup.find("iframe")
                        if iframe:
                            pdf_url = iframe.get("src")

                    if not pdf_url:
                        embed = soup.find("embed")
                        if embed:
                            pdf_url = embed.get("src")

                    print("FINAL PDF URL:", pdf_url)

                    if pdf_url:

                        pdf_url = urljoin(response.url, pdf_url)

                        print("DOWNLOADING:", pdf_url)

                        safe_filename = sanitize_filename(doi)

                        pdf_path = os.path.join(
                            save_path,
                            f"{safe_filename}.pdf"
                        )

                        print("ABOUT TO CALL download_pdf()")
                        print("PDF URL:", pdf_url)
                        for attempt in range(3):

                            if download_pdf(session, pdf_url, pdf_path):

                                success = True

                                downloaded_count += 1
                                prefix_success[prefix] += 1

                                print(
                                    f"[Downloaded={downloaded_count}] "
                                    f"[Missing={missing_count}] "
                                    f"[Failed={failed_count}] "
                                    f"[DDoS={ddos_count}]"
                                )

                                break

                            else:
                                print("DOWNLOAD FAILED")

                                wait = random.uniform(
                                    5 * (attempt + 1),
                                    10 * (attempt + 1)
                                )

                                print(f"Retrying in {wait:.1f}s")
                                time.sleep(wait)

                        if success:
                            break

                    else:
                        print("\n----- RESPONSE TITLE -----")
                        print(soup.title)

                        print("\n----- FIRST 2000 CHARS -----")
                        print(response.text[:2000])
                        logging.error(f"Failed to find PDF link for DOI {doi}")

                except requests.RequestException as e:
                    logging.error(f"Request failed: {e}")
                    time.sleep(delay)

                time.sleep(random.uniform(2, 5))
                if article_missing:
                    break
            if article_missing:
                break
            if success:
                break

            time.sleep(random.uniform(2, 5))

            attempts += 1
            sleep_time = random.uniform(
                delay * attempts,
                delay * attempts * 2
            )

            time.sleep(sleep_time)

            if article_missing:
                break

        # Record failures
        if article_missing:
            missing_dois.add(doi)
        elif not success:

            failed_count += 1

            print(
                f"[Downloaded={downloaded_count}] "
                f"[Missing={missing_count}] "
                f"[Failed={failed_count}] "
                f"[DDoS={ddos_count}]"
                f"[Proxy={proxy_count}]"
            )

            logging.error(
                f"Failed to process DOI {doi} after {max_retries} attempts."
            )

            failed_dois.add(doi)

    # Save failed DOIs for review
    if missing_dois:
        missing_file_path = os.path.join(
            save_path,
            "missing_dois.tsv"
        )

        with open(missing_file_path, "w") as f:
            for doi in missing_dois:
                f.write(f"{doi}\n")

    if failed_dois:
        failed_file_path = os.path.join(save_path, "failed_dois.tsv")
        with open(failed_file_path, 'w') as failed_file:
            for failed_doi in failed_dois:
                failed_file.write(f"{failed_doi}\n")
        logging.info(
            f"Failed DOIs saved to {failed_file_path}"
        )

    if proxy_dois:
        proxy_file_path = os.path.join(
            save_path,
            "proxy_dois.tsv"
        )
        with open(proxy_file_path, "w") as proxy_file:
            for doi in proxy_dois:
                proxy_file.write(f"{doi}\n")
        logging.info(
            f"Proxy DOIs saved to {proxy_file_path}"
        )

    if ddos_dois:
        ddos_file_path = os.path.join(save_path, "ddos_dois.tsv")
        with open(ddos_file_path, 'w') as ddos_file:
            for ddos_doi in ddos_dois:
                ddos_file.write(f"{ddos_doi}\n")

        logging.info(f"DDoS DOIs saved to {ddos_file_path}")
    session.close()
    total_dois = len(cleaned_dois)

    print("\n")
    print("=" * 60)
    print("DOWNLOAD SUMMARY")
    print("=" * 60)

    print(f"Total DOIs      : {total_dois}")
    print(f"Downloaded PDFs : {downloaded_count}")
    print(f"Missing Articles: {missing_count}")
    print(f"Failed DOIs     : {failed_count}")
    print(f"DDoS Events     : {ddos_count}")
    print(f"Proxy Events     : {proxy_count}")
    print(f"DDoS Affected DOIs: {len(ddos_dois)}")
    print(f"Missing DOIs count: {len(missing_dois)}")
    print(f"Failed DOIs count: {len(failed_dois)}")
    print(f"Proxy DOIs count: {len(proxy_dois)}")

    if total_dois > 0:
        print(
            f"Success Rate    : "
            f"{100 * downloaded_count / total_dois:.2f}%"
        )
    print("\n")
    print("=" * 60)
    print("DOI PREFIX STATISTICS")
    print("=" * 60)

    for prefix in sorted(prefix_total):
        total = prefix_total[prefix]

        success = prefix_success[prefix]

        rate = (
            100 * success / total
            if total > 0 else 0
        )

        print(
            f"{prefix:<15}"
            f"{success:>5}/{total:<5}"
            f" ({rate:5.1f}%)"
        )
    print("Loaded", len(cleaned_dois), "DOIs")
    print(cleaned_dois[:3])

    return {
        "total": total_dois,
        "downloaded": downloaded_count,
        "missing": len(missing_dois),
        "failed": len(failed_dois),
        "ddos": len(ddos_dois),
        "Proxy": len(proxy_dois),
        "success_rate": (100 * downloaded_count / total_dois if total_dois > 0 else 0)
    }
############################################################################
Drug_Protein_InputData = []
timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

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

master_summary = (r"MasterDownloadSummary.tsv")

if not os.path.exists(master_summary):
    with open(master_summary, "w", encoding="utf-8") as f:
        f.write(
            "Timestamp\t"
            "ProteinID\t"
            "Name\t"
            "TotalDOIs\t"
            "Downloaded\t"
            "Missing\t"
            "Failed\t"
            "DDoS\t"
            "Proxy\t"
            "Success_rate_percent\n"
        )

for ID, Name in zip(ID, SanitizedFileNames):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    results = download_pdfs_from_dois(
        rf'Output\UniqueDOIs\{ID}_UniqueDOIs.jsonl',
        fr'Output\DownloadedPapers\{Name}',
        max_retries=2,
        delay=10
    )

    with open(master_summary, "a", encoding="utf-8") as f:
        f.write(
            f"{timestamp}\t"
            f"{ID}\t"
            f"{Name}\t"
            f"{results['total']}\t"
            f"{results['downloaded']}\t"
            f"{results['missing']}\t"
            f"{results['failed']}\t"
            f"{results['ddos']}\t"
            f"{results['Proxy']}\t"
            f"{results['success_rate']:.2f}\n"
        )

    sleep_time = random.uniform(30, 90)
    print(f"Sleeping for {sleep_time:.2f} seconds before the next request...")
    time.sleep(sleep_time)
