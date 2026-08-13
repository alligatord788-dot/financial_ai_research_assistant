from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

try:
    from langchain_community.vectorstores import FAISS
except ImportError:
    FAISS = None


# Convert extracted PDF and web text into LangChain Document objects.
# Explain: Document keeps text and metadata together, so we know where each answer came from.
def make_documents(pdf_text="", web_items=None, pdf_name="Uploaded PDF"):
    web_items = web_items or []
    documents = []

    if pdf_text.strip():
        documents.append(
            Document(
                page_content=pdf_text,
                metadata={"source_type": "PDF", "source": pdf_name},
            )
        )

    for item in web_items:
        url = item.get("url", "")
        text = item.get("text", "")
        if text.strip():
            documents.append(
                Document(
                    page_content=text,
                    metadata={"source_type": "URL", "source": url},
                )
            )

    return documents


# Split long documents into smaller pieces before embedding.
# Explain: LLMs and vector search work better with focused chunks than with one huge report.
def split_documents(documents, chunk_size=1000, chunk_overlap=150):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    return splitter.split_documents(documents)


# Build a FAISS vector database from document chunks.
# Explain: FAISS stores embeddings locally and lets us search by meaning.
def build_vector_store(chunks, api_key=None):
    if FAISS is None:
        raise ImportError(
            "FAISS requires langchain-community and faiss-cpu. "
            "Install them with: python -m pip install langchain-community faiss-cpu"
        )

    embeddings = OpenAIEmbeddings(api_key=api_key)
    return FAISS.from_documents(chunks, embeddings)


# Retrieve the most relevant chunks for the question.
# Explain: k means how many chunks we want to send to the LLM.
def retrieve_chunks(vector_store, question, k=5):
    return vector_store.similarity_search(question, k=k)


# Convert retrieved chunks into a clean text block for the answer prompt.
# Explain: this is the exact RAG context passed to the writer chain.
def format_retrieved_context(chunks):
    formatted = []

    for index, chunk in enumerate(chunks, start=1):
        source_type = chunk.metadata.get("source_type", "Source")
        source = chunk.metadata.get("source", "Unknown")
        text = " ".join(chunk.page_content.split())

        formatted.append(
            f"[Retrieved Chunk {index} | {source_type}: {source}]\n{text}"
        )

    return "\n\n".join(formatted)


# Full RAG helper used by pipeline.py.
# Explain: source text -> documents -> chunks -> FAISS -> relevant chunks -> context.
def create_rag_context(question, pdf_text="", web_items=None, pdf_name="Uploaded PDF", api_key=None):
    documents = make_documents(pdf_text, web_items, pdf_name)
    chunks = split_documents(documents)

    if not chunks:
        return {
            "context": "",
            "chunks": [],
            "document_count": 0,
            "chunk_count": 0,
            "vector_database": "FAISS",
        }

    vector_store = build_vector_store(chunks, api_key)
    retrieved_chunks = retrieve_chunks(vector_store, question)
    context = format_retrieved_context(retrieved_chunks)

    return {
        "context": context,
        "chunks": retrieved_chunks,
        "document_count": len(documents),
        "chunk_count": len(chunks),
        "vector_database": "FAISS",
    }
