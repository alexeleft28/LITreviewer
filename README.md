1 - SOURCES FOR API KEY REGISTRATION
------------------------------------------------------------
 - Scopus/Science Direct: https://dev.elsevier.com/
 - WosStarter python client for Scopus: https://github.com/clarivate/wosstarter_python_client/blob/master/docs/apis/tags/DocumentsApi.md#documents_get
 - Springer Link/BioMed Central: https://dev.springernature.com/#api
 - Clarivate Web of Science: https://developer.clarivate.com/apis/wos-starter
 - Google Scholar: https://serpapi.com/google-scholar-api
 - SerpApi package for Google Scholar: https://github.com/serpapi/serpapi-python/blob/master/README.md
 - Semantic Scholar: https://www.semanticscholar.org/product/api#api-key-form


2 - INSTALLATION
------------------------------------------------------------
1 - Run "pip install requirements.txt" in terminal
2 - Run "pip install requests, pandas, clarivate, feedparser, serpapi, playwright, bs4" in terminal
3 - Run "pip install git+https://github.com/clarivate/wosstarter_python_client.git" in terminal
4 - Run "playwright install" in termainal 


3 - TUTORIAL
------------------------------------------------------------
 - NOTE: Files should be saved as jsonl, the names should be edited, the extension should not. 
 
 1- Create a two column input file, for drugs the first column will be DrugBank IDs and the second will be drug names, for proteins the first column will be UniProt IDs and the second will be primary gene names. No headers in either input file. 
 
	 -See ExampleDrugsInputFile.tsv and ExampleTargetsInputFile.tsv for examples.
	 
 2- Run CreateDirectories.py
 
	 -Provide the input filepath and name
	 
	 -Provide the output filepath to write directories to and either specify if the ID or name should be used
	 
 3- Run main.py
 
	 -scopus_api_to_doi: Provide API key, specify query terms and ID or name, provide output filepaths for API output and scraped DOIs, number of pages to search, page size (5 is defult), view (standard or complete) and publication year. 
	 
	 -ScienceDirect_api_to_doi: Specify query terms and ID or name, provide API key, provide output filepaths for API output and scraped DOIs, number of pages to search (5 is default), page size (25 is default, max is 200). 
	 
	 -SpringerLink_api_to_doi: Specify query terms and ID or name, provide API key, provide output filepaths for API output and scraped DOIs, number of pages to search (default is 5), page size (10 is default). 
	 
	 -semantic_scholar_api_to_doi: Provide endpoint link, provide API key, specify query terms and ID or name, provide output filepaths for API output and scraped DOIs.
	 
	 -clarivate_wos_api_to_doi: Provide API key, spcify query terms and ID or name, provide additional arguments (database to query, results per page, pages to scrape, filtering results), provide output filepaths for API output and scraped DOIs.
	 
	 -fetch_biorxiv_dois/fetch_medrxiv_dois: Specify query terms and ID or name, provide output filepath to save DOIs, specify start and end of publication years range under from_dateand to_date, specify numbr of pages to scrape by multiples of 100 under max_results, provide number of result per page (100 is standard), specify server as either biorxiv or medrxiv.
	 
	 -fetch_arxiv_dois: Specify query terms and ID or name, provide output filepath and filename to save scraped DOIs, the number of pages to scrape by multiples of 100, the number of items per page (50 is default), the start and end of publication years range. 
	 
	 -fetch_bmc_dois: Specify query terms and ID or name, specify start and end of publication years range using from_year and to_year, provide API key, specify output filepath to save DOIs, specify number of pages to scrape by multiples of 10 under max_results, specify number of results per page (10 is default, max is 50). 
	 
	 -fetch_pmc_dois: Specify query terms and ID or nme, number of  pages to scrape by multiple of 100 (default is 200), output filepath to save DOIs, start and end of publication year range. 
	 
	 -fetch_pubmed_dois: Specify query terms and ID or nme, number of  pages to scrape by multiple of 100 (default is 200), output filepath to save DOIs, start and end of publication year range.
	 
	 -RunUniProt [FOR PROTEINS ONLY]: Specify a list of disease terms under disease_keywords, specify a list of pathways under pathway_keywords, specify a list of receptors/targets under target_keywords,provide both ID and name from input file, specify which search terms to use under keywords, specify start and end of publication year range, provide output filepath to save DOIs. 
	 
	 -Provide input filepath/filename
	 
	 -Provide desired rest interval between searches using sleep_time
	 
 4- Run GoogleScholarAPI.py
 
	 -Provide input filepath and name
	 
	 -Provide API key
	 
	 -Specify search query and ID or name, publication year range, number of pages to scrape, output filepath to save DOIs, first page to search.
	 
 5- Run GoogleScholarDOI.py
 
	 -Specify input filepath and name
	 
	 -Specify input filepath and name from GoogleScholarAPI output files, specify output filepath and name for extracted DOIs.
	 
	 -Specify range for delays between requests under sleep_time
	 
	 -Specifiy filepaths and names for extracted DOI files
	 
	 -Specify filepaths for Google Scholar output
	 
 6- Run Remove_duplicate_DOIs.py
 
	 -Provide input filepth and name
	 
	 -Provide filepath where individual DOI jsonl files are stored
	 
	 -Provide filepath for unique DOI files to be stored
	 
 7- Run DoiDownloadSciHub.py
 
	 -Provide input filepath and name
	 
	 -Provide filepth and name for master summary file
	 
	 -Provide filepaths for unique DOI files and location to save downloaded PDFs
	 
	 -Specify max number of retries, delay interval, random sleep interval
