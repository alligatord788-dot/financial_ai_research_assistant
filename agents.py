from langchain.agents import create_agent
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from tools import read_pdf, scrape_url


# Create the OpenAI model only when the pipeline runs.
# Explain: api_key is optional because the user can set it in terminal or paste it in Chainlit.
def get_llm(model_name="gpt-4o-mini", api_key=None):
    if api_key:
        return ChatOpenAI(model=model_name, temperature=0, api_key=str(api_key))

    return ChatOpenAI(model=model_name, temperature=0)


# Agent 1: decides when to scrape a URL.
def build_web_agent(model_name="gpt-4o-mini", api_key=None):
    return create_agent(
        model=get_llm(model_name, api_key),
        tools=[scrape_url],
    )


# Agent 2: decides when to read a PDF.
def build_pdf_agent(model_name="gpt-4o-mini", api_key=None):
    return create_agent(
        model=get_llm(model_name, api_key),
        tools=[read_pdf],
    )


# Writer chain: converts gathered content into a structured answer.
def write_answer(question, research, model_name="gpt-4o-mini", api_key=None):
    writer_prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are a financial research assistant. Write clear answers only from the given source context.",
            ),
            (
                "human",
                """
Question:
{question}

Research content:
{research}

Write the answer in this format:
- Short Answer
- Key Points
- Risks / Concerns
- Sources Used

Rules:
- Use only the retrieved source context.
- If the context is insufficient, say what is missing.
- Mention the PDF or URL source names where possible.
""",
            ),
        ]
    )
    writer_chain = writer_prompt | get_llm(model_name, api_key) | StrOutputParser()
    return writer_chain.invoke({"question": question, "research": research})


# Summary chain: creates a short financial brief from all gathered content.
def write_summary(research, model_name="gpt-4o-mini", api_key=None):
    summary_prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are a financial research assistant. Summarize only from the retrieved source context.",
            ),
            (
                "human",
                """
Research content:
{research}

Create a short financial research brief with:
- Business Overview
- Financial Highlights
- Key Risks
- Outlook
""",
            ),
        ]
    )
    summary_chain = summary_prompt | get_llm(model_name, api_key) | StrOutputParser()
    return summary_chain.invoke({"research": research})
