import asyncio
import inspect
from pathlib import Path

from agents import write_answer, write_summary
from rag import create_rag_context
from tools import read_pdf_text, scrape_url_text


# Add one step to the activity log and optionally show it in the UI.
def add_step(state, message, progress_callback=None):
    state["steps"].append(message)
    print(message)

    if progress_callback:
        progress_callback(message)


# Add one live step in Chainlit.
# Explain: async steps let the UI show progress while slow model/API calls are still running.
async def add_step_live(state, message, progress_callback=None):
    state["steps"].append(message)
    print(message)

    if progress_callback:
        result = progress_callback(message)
        if inspect.isawaitable(result):
            await result


# Run the full research pipeline.
# Input can include a question, a PDF path and one or more URLs.
def run_research_pipeline(
    question,
    pdf_path="",
    urls=None,
    model_name="gpt-4o-mini",
    api_key=None,
    progress_callback=None,
):
    urls = urls or []
    state = {"steps": []}

    add_step(state, "Started research pipeline", progress_callback)

    # Step 1: Read PDF if user provided one.
    if pdf_path:
        add_step(state, "PDF reader is extracting text from the uploaded document", progress_callback)
        state["pdf_content"] = read_pdf_text(pdf_path)
        state["pdf_name"] = Path(pdf_path).name
        add_step(state, "PDF text extraction completed", progress_callback)
    else:
        state["pdf_content"] = ""
        state["pdf_name"] = "No PDF"
        add_step(state, "No PDF uploaded, skipping PDF reading", progress_callback)

    # Step 2: Scrape URLs if user provided web links.
    web_items = []
    if urls:
        add_step(state, "Web reader is preparing to scrape URLs", progress_callback)

        for url in urls:
            add_step(state, f"Web reader is scraping: {url}", progress_callback)
            web_text = scrape_url_text(url)
            web_items.append({"url": url, "text": web_text})
            add_step(state, f"Web text extraction completed: {url}", progress_callback)
    else:
        add_step(state, "No URLs provided, skipping web reading", progress_callback)

    state["web_items"] = web_items
    state["web_content"] = "\n\n".join(item["text"] for item in web_items)

    # Step 3: Build the RAG vector database and retrieve the most relevant chunks.
    add_step(state, "Splitting source text into RAG chunks", progress_callback)
    add_step(state, "Creating OpenAI embeddings and FAISS vector database", progress_callback)
    rag_result = create_rag_context(
        question=question,
        pdf_text=state["pdf_content"],
        web_items=web_items,
        pdf_name=state["pdf_name"],
        api_key=api_key,
    )
    state["rag"] = rag_result
    state["research"] = rag_result["context"]
    add_step(
        state,
        (
            f"Retrieved top source chunks from {rag_result['vector_database']} "
            f"({rag_result['chunk_count']} chunks indexed)"
        ),
        progress_callback,
    )

    # Step 4: Writer chain answers the user question.
    add_step(state, "Writer chain is creating the final answer from retrieved chunks", progress_callback)
    state["answer"] = write_answer(question, state["research"], model_name, api_key)

    # Step 5: Summary chain creates research brief.
    add_step(state, "Summary chain is creating the research brief from retrieved chunks", progress_callback)
    state["summary"] = write_summary(state["research"], model_name, api_key)

    add_step(state, "Research pipeline completed", progress_callback)

    return state


# Async version used by Chainlit so the activity log appears live.
async def run_research_pipeline_live(
    question,
    pdf_path="",
    urls=None,
    model_name="gpt-4o-mini",
    api_key=None,
    progress_callback=None,
):
    urls = urls or []
    state = {"steps": []}

    await add_step_live(state, "Started research pipeline", progress_callback)

    if pdf_path:
        await add_step_live(state, "PDF reader is extracting text from the uploaded document", progress_callback)
        state["pdf_content"] = await asyncio.to_thread(read_pdf_text, pdf_path)
        state["pdf_name"] = Path(pdf_path).name
        await add_step_live(state, "PDF text extraction completed", progress_callback)
    else:
        state["pdf_content"] = ""
        state["pdf_name"] = "No PDF"
        await add_step_live(state, "No PDF uploaded, skipping PDF reading", progress_callback)

    web_items = []
    if urls:
        await add_step_live(state, "Web reader is preparing to scrape URLs", progress_callback)

        for url in urls:
            await add_step_live(state, f"Web reader is scraping: {url}", progress_callback)
            web_text = await asyncio.to_thread(scrape_url_text, url)
            web_items.append({"url": url, "text": web_text})
            await add_step_live(state, f"Web text extraction completed: {url}", progress_callback)
    else:
        await add_step_live(state, "No URLs provided, skipping web reading", progress_callback)

    state["web_items"] = web_items
    state["web_content"] = "\n\n".join(item["text"] for item in web_items)

    await add_step_live(state, "Splitting source text into RAG chunks", progress_callback)
    await add_step_live(state, "Creating OpenAI embeddings and FAISS vector database", progress_callback)
    rag_result = await asyncio.to_thread(
        create_rag_context,
        question,
        state["pdf_content"],
        web_items,
        state["pdf_name"],
        api_key,
    )
    state["rag"] = rag_result
    state["research"] = rag_result["context"]
    await add_step_live(
        state,
        (
            f"Retrieved top source chunks from {rag_result['vector_database']} "
            f"({rag_result['chunk_count']} chunks indexed)"
        ),
        progress_callback,
    )

    await add_step_live(state, "Writer chain is creating the final answer from retrieved chunks", progress_callback)
    state["answer"] = await asyncio.to_thread(write_answer, question, state["research"], model_name, api_key)

    await add_step_live(state, "Summary chain is creating the research brief from retrieved chunks", progress_callback)
    state["summary"] = await asyncio.to_thread(write_summary, state["research"], model_name, api_key)

    await add_step_live(state, "Research pipeline completed", progress_callback)

    return state


if __name__ == "__main__":
    question = input("Enter your question: ")
    pdf_path = input("Enter PDF path, or press Enter to skip: ")
    url_text = input("Enter URLs separated by comma, or press Enter to skip: ")
    urls = [url.strip() for url in url_text.split(",") if url.strip()]

    result = run_research_pipeline(question, pdf_path, urls)

    print("\nAnswer:\n", result["answer"])
    print("\nResearch Brief:\n", result["summary"])
