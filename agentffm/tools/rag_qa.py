import os
from typing import List

from agentffm.utils import retrieval_qa_bypass_token_limit


def load_pdf_documents(
    paper_dir: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 50,
) -> List:
    """Load PDFs from a directory and split them into LangChain documents."""
    from langchain.text_splitter import CharacterTextSplitter
    from langchain_community.document_loaders import PyPDFLoader

    documents = []
    if not os.path.exists(paper_dir):
        return documents

    text_splitter = CharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    for paper_file in os.listdir(paper_dir):
        if not paper_file.endswith(".pdf"):
            continue

        paper_file_path = os.path.join(paper_dir, paper_file)
        try:
            pages = PyPDFLoader(paper_file_path).load_and_split()
            documents.extend(text_splitter.split_documents(pages))
        except Exception as e:
            print(f"Error processing {paper_file_path}: {e}")

    return documents


def answer_question_with_papers(
    query: str,
    paper_dir: str,
    embedding_model: str = "text-embedding-3-large",
    llm_model: str = "gpt-4o",
    temperature: float = 0.3,
):
    """Answer a question using a FAISS index built from PDFs in paper_dir."""
    from langchain_community.chat_models import ChatOpenAI
    from langchain_community.embeddings import OpenAIEmbeddings
    from langchain_community.vectorstores import FAISS

    if not os.path.exists(paper_dir):
        return "No papers found in the directory. Use generic design guidelines instead."

    documents = load_pdf_documents(paper_dir)
    if not documents:
        return "No valid documents found to construct vector storage."

    try:
        faiss_vectorstore = FAISS.from_documents(
            documents,
            OpenAIEmbeddings(model=embedding_model),
        )
        llm = ChatOpenAI(model_name=llm_model, temperature=temperature)
        return retrieval_qa_bypass_token_limit(faiss_vectorstore, query, llm)
    except Exception as e:
        print(f"Error constructing vector store or during retrieval: {e}")
        return "Error in retrieval process."
