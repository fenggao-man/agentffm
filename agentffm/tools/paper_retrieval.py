import os
import re
import time
from typing import List, Optional

import requests

from agentffm.utils import download_pdf


SEMANTIC_SCHOLAR_API = "https://api.semanticscholar.org/graph/v1/paper/search"
SEMANTIC_SCHOLAR_API_KEY = "P5pZs85BTC4MGCCNIQaDPaO2ktEIVZI08JKKBTox"


def _parse_year_filter(query: str) -> Optional[str]:
    year_match = re.search(r'year:\s*"([^"]+)"', query, re.IGNORECASE)
    if year_match:
        return year_match.group(1)
    return None


def download_relevant_papers_for_query(
    query: str,
    paper_dir: str,
    max_papers: int = 10,
    max_retries: int = 3,
    retry_wait: int = 5,
) -> List[str]:
    """Search Semantic Scholar and download open-access PDFs for a query."""
    print(f"Searching for papers on: {query}")

    papers_downloaded: List[str] = []
    params = {
        "query": query,
        "fields": "title,url,abstract,isOpenAccess,openAccessPdf",
        "limit": max_papers,
    }

    year = _parse_year_filter(query)
    if year:
        params["year"] = year

    headers = {"x-api-key": os.getenv("SEMANTIC_SCHOLAR_API_KEY", SEMANTIC_SCHOLAR_API_KEY)}

    response = None
    for attempt in range(1, max_retries + 1):
        try:
            response = requests.get(
                SEMANTIC_SCHOLAR_API,
                headers=headers,
                params=params,
                timeout=30,
            )
            if response.status_code == 200:
                break

            print(
                f"Error fetching papers from Semantic Scholar. Status Code: "
                f"{response.status_code}. Attempt {attempt}/{max_retries}"
            )
            if attempt < max_retries:
                time.sleep(retry_wait)
        except requests.exceptions.RequestException as e:
            print(
                f"Error fetching papers from Semantic Scholar. Error: {e}. "
                f"Attempt {attempt}/{max_retries}"
            )
            if attempt < max_retries:
                time.sleep(retry_wait)

    if response is None or response.status_code != 200:
        print("Error fetching papers from Semantic Scholar after retries.")
        return papers_downloaded

    try:
        results = response.json().get("data", [])
    except ValueError as e:
        print(f"Error parsing Semantic Scholar response JSON: {e}")
        return papers_downloaded

    for paper in results:
        title = paper.get("title", "Untitled")
        open_access_pdf = paper.get("openAccessPdf")
        if not isinstance(open_access_pdf, dict):
            continue

        pdf_url = open_access_pdf.get("url")
        if not pdf_url:
            continue

        file_path = download_pdf(pdf_url, title, paper_dir)
        if file_path:
            papers_downloaded.append(file_path)
        time.sleep(2)

    return papers_downloaded
