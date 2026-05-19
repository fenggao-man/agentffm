from langchain.tools import tool

from agentffm.tools.biomedical_lookup import (
    fetch_uniprot_fasta_by_id,
    get_drug_smiles_from_chembl,
    get_uniprot_ids_by_name,
    search_web,
)
from agentffm.tools.extraction_io import save_extraction_results
from agentffm.tools.paper_retrieval import download_relevant_papers_for_query
from agentffm.tools.rag_qa import answer_question_with_papers


UNIPROT_NUM_IDS = 1
MAX_PAPERS = 10
EMBEDDING_MODEL = "text-embedding-3-large"
PAPER_DIR = "papers"


@tool
def search(query):
    """
    This tool performs a search on Google using Serper and returns relevant information for the query.
    It is particularly used for identifying existing drug molecules associated with a specific target protein.
    """
    return search_web(query)


@tool
def get_uniprot_ids(protein_name: str):
    """
    Searches for UniProt IDs based on a given protein name and returns the IDs.
    Strictly pass the protein name itself, like "TP53" or "EGFR".
    """
    return get_uniprot_ids_by_name(protein_name, num_ids=UNIPROT_NUM_IDS)


@tool
def fetch_uniprot_fasta(uniprot_id):
    """
    Fetch the FASTA sequence using the UniProt ID.
    """
    return fetch_uniprot_fasta_by_id(uniprot_id)


@tool
def save_results(input_str: str) -> str:
    """
    Save content to a file. Input should be a valid JSON string.
    """
    return save_extraction_results(input_str)


@tool
def get_drug_smiles(drug_name: str):
    """
    Fetch the drug molecule SMILES of a given drug name from ChEMBL.
    """
    return get_drug_smiles_from_chembl(drug_name)


@tool
def question_answering(query: str):
    """
    This tool performs question and answering using the downloaded research papers through a RAG approach.
    It constructs a vector storage of all document embeddings and then performs retrieval and response generation.
    """
    return answer_question_with_papers(
        query,
        paper_dir=PAPER_DIR,
        embedding_model=EMBEDDING_MODEL,
    )


@tool
def download_relevant_papers(query: str):
    """
    Searches for and downloads relevant academic papers related to a given research query.
    This function uses the Semantic Scholar API to search for papers and download them if they are open access.
    Query should be constructed in a way that it can be used to search for relevant papers.
    Example: download_relevant_papers("drug molecule for <<target protein>> year: \"2023-\"")
    Do not use year unless it is specified in instructions.
    """
    return download_relevant_papers_for_query(
        query,
        paper_dir=PAPER_DIR,
        max_papers=MAX_PAPERS,
    )
