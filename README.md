# Financial AI Research Assistant

This is a simple Chainlit + LangChain + FAISS RAG assistant for financial research.

It uses only a few important files:

```text
tools.py       -> PDF reading and web scraping tools
rag.py         -> text chunks, OpenAI embeddings, FAISS vector database and retrieval
agents.py      -> OpenAI model, prompts and writer chains
pipeline.py    -> step-by-step RAG pipeline
chainlit_app.py -> Chainlit chat UI
requirements.txt
```

## Run

```powershell
cd E:\Internship\projects\financial_ai_research_assistant
..\.venv-chainlit\Scripts\chainlit.exe run chainlit_app.py
```

If dependencies are missing, install once from the projects folder:

```powershell
cd E:\Internship\projects
.\.venv-chainlit\Scripts\python.exe -m pip install -r financial_ai_research_assistant\requirements.txt
```

## API Key

You can paste the OpenAI API key inside the Chainlit settings panel.

You can also set it in terminal before running:

```powershell
$env:OPENAI_API_KEY="your_key_here"
```

## How To Use The UI

Use the buttons in the chat:

```text
Upload PDF Report   -> annual report PDF
Add Investor URLs   -> quarterly result or investor pages
Add News URLs       -> news or market update links
View Sources        -> check saved sources
Clear Sources       -> reset the current run
```

Then type only your research question:

```text
Compare the uploaded annual report and investor updates. Give financial highlights, outlook and key risks.
```

## How It Works

```text
PDF / investor URLs / news URLs
-> PDF reader extracts PDF text
-> Web reader scrapes URL text using BeautifulSoup
-> Text is split into chunks
-> OpenAI embeddings convert chunks into vectors
-> FAISS stores vectors as a local vector database
-> Similarity search retrieves the most relevant chunks
-> Writer chain answers only from retrieved chunks
-> Summary chain creates a research brief from retrieved chunks
-> Chainlit shows live agent activity
```

## Vector Database Used

This project uses **FAISS** as the vector database.

FAISS is used locally inside `rag.py`. It stores embeddings of PDF and web chunks, then returns the most relevant chunks for the user's question.

Chroma is not used in this project. Chroma is another vector database option, but for this beginner-friendly version FAISS is simpler and easier to explain.

## Example Questions

```text
What are the key risks mentioned?
Summarize the business overview.
What are the financial highlights?
What is the future outlook?
Compare annual report risks with latest investor updates.
```
