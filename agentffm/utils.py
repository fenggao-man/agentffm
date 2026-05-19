import os
from pathlib import Path
from typing import Optional

import requests


def retrieval_qa_bypass_token_limit(
    vector_store,
    prompt: str,
    llm,
    k: int = 10,
    fetch_k: int = 50,
    min_k: int = 2,
    chain_type: str = "stuff",
):
    """Run RetrievalQA and reduce retrieved chunks when model context is exceeded."""
    from langchain.chains import RetrievalQA
    from langchain.memory import ConversationBufferMemory
    from openai import OpenAIError

    while k >= min_k:
        try:
            retriever = vector_store.as_retriever(
                search_type="mmr",
                search_kwargs={"k": k, "fetch_k": fetch_k},
            )
            qa_chain = RetrievalQA.from_chain_type(
                llm=llm,
                chain_type=chain_type,
                retriever=retriever,
                memory=ConversationBufferMemory(),
            )
            return qa_chain.run({"query": prompt})
        except OpenAIError as e:
            if "maximum context length" in str(e):
                k -= 1
                continue
            raise

    return "Unable to answer because retrieved context exceeds the model token limit."


def download_pdf(url: str, title: str, paper_dir: str) -> Optional[str]:
    """Download a PDF and save it under a sanitized title."""
    try:
        response = requests.get(url, stream=True)
        if response.status_code != 200:
            print(f"Failed to download: {title} ({url})")
            return None

        filename = "".join(c if c.isalnum() else "_" for c in title)[:100] + ".pdf"
        Path(paper_dir).mkdir(parents=True, exist_ok=True)
        file_path = os.path.join(paper_dir, filename)

        with open(file_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=1024):
                f.write(chunk)

        return file_path
    except Exception as e:
        print(f"Error downloading {title}: {str(e)}")
        return None
