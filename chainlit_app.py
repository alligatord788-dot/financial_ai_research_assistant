import os
from pathlib import Path

import chainlit as cl
from chainlit.input_widget import Select, TextInput

from pipeline import run_research_pipeline_live
from tools import UPLOAD_DIR


# Chainlit chat UI for the research assistant.
# The chat box is only for research questions.
# Source buttons collect PDFs and URLs before the question is asked.
@cl.on_chat_start
async def on_chat_start():
    cl.user_session.set("openai_api_key", os.getenv("OPENAI_API_KEY", ""))
    cl.user_session.set("pdf_path", "")
    cl.user_session.set("investor_urls", "")
    cl.user_session.set("news_urls", "")
    cl.user_session.set("waiting_for_urls", False)
    cl.user_session.set("url_source_type", "")

    settings = await cl.ChatSettings(
        [
            TextInput(
                id="openai_api_key",
                label="OpenAI API Key",
                placeholder="Paste your OpenAI API key here",
                initial=os.getenv("OPENAI_API_KEY", ""),
            ),
            Select(
                id="answer_style",
                label="Answer Style",
                values=["Balanced", "Brief", "Detailed"],
                initial_index=0,
            ),
        ]
    ).send()

    cl.user_session.set("openai_api_key", settings.get("openai_api_key", "").strip())
    cl.user_session.set("answer_style", settings.get("answer_style", "Balanced"))

    await cl.Message(
        content=(
            "# Financial AI Research Assistant\n\n"
            "A focused workspace for annual reports, investor pages and market/news updates.\n\n"
            "**Workflow:** add sources -> ask one clean question -> get answer, brief and agent activity.\n\n"
            "**Example question:**\n\n"
            "`Compare the uploaded annual report and latest investor updates. Give financial highlights, outlook and key risks.`"
        ),
        actions=[
            cl.Action(name="upload_pdf", label="Upload PDF Report", tooltip="Upload annual report PDF", payload={}),
            cl.Action(name="paste_investor_urls", label="Add Investor URLs", tooltip="Paste quarterly result or investor page URLs", payload={}),
            cl.Action(name="paste_news_urls", label="Add News URLs", tooltip="Paste news or market update URLs", payload={}),
            cl.Action(name="view_sources", label="View Sources", tooltip="Show saved PDF and URLs", payload={}),
            cl.Action(name="clear_sources", label="Clear Sources", tooltip="Remove saved PDF and URLs", payload={}),
        ],
    ).send()


@cl.on_settings_update
async def on_settings_update(settings):
    cl.user_session.set("openai_api_key", settings.get("openai_api_key", "").strip())
    cl.user_session.set("answer_style", settings.get("answer_style", "Balanced"))
    await cl.Message(content="Settings saved. Add sources or ask your research question.").send()


def get_source_summary():
    pdf_text = cl.user_session.get("pdf_path") or "No PDF"
    investor_urls = cl.user_session.get("investor_urls") or "No investor URLs"
    news_urls = cl.user_session.get("news_urls") or "No news URLs"
    return (
        f"**PDF Report:** `{pdf_text}`\n\n"
        f"**Investor URLs:** `{investor_urls}`\n\n"
        f"**News URLs:** `{news_urls}`"
    )


def get_source_actions():
    return [
        cl.Action(name="upload_pdf", label="Upload PDF Report", tooltip="Upload annual report PDF", payload={}),
        cl.Action(name="paste_investor_urls", label="Add Investor URLs", tooltip="Paste investor/result page URLs", payload={}),
        cl.Action(name="paste_news_urls", label="Add News URLs", tooltip="Paste news or market update URLs", payload={}),
        cl.Action(name="view_sources", label="View Sources", tooltip="Show saved PDF and URLs", payload={}),
        cl.Action(name="clear_sources", label="Clear Sources", tooltip="Remove saved sources", payload={}),
    ]


@cl.action_callback("upload_pdf")
async def upload_pdf(action):
    files = await cl.AskFileMessage(
        content="Upload one PDF annual report.",
        accept=["application/pdf"],
        max_size_mb=50,
        max_files=1,
        timeout=90,
    ).send()

    if files:
        uploaded_file = files[0]
        source_path = Path(uploaded_file.path)
        target_path = UPLOAD_DIR / uploaded_file.name
        target_path.write_bytes(source_path.read_bytes())
        cl.user_session.set("pdf_path", str(target_path))

    await cl.Message(
        content=(
            "PDF source saved.\n\n"
            f"{get_source_summary()}\n\n"
            "Add URLs or ask your research question now."
        ),
        actions=get_source_actions(),
    ).send()


async def ask_for_urls(source_type, label, example_url):
    cl.user_session.set("waiting_for_urls", True)
    cl.user_session.set("url_source_type", source_type)
    await cl.Message(
        content=(
            f"Paste one or more **{label}** in the chat now.\n\n"
            "Example:\n"
            f"`{example_url}`\n\n"
            "I will save it as a source, not run the research pipeline."
        ),
    ).send()


@cl.action_callback("paste_investor_urls")
async def paste_investor_urls(action):
    await ask_for_urls(
        "investor_urls",
        "investor / quarterly result URLs",
        "https://www.infosys.com/investors/reports-filings/quarterly-results.html",
    )


@cl.action_callback("paste_news_urls")
async def paste_news_urls(action):
    await ask_for_urls(
        "news_urls",
        "news / market update URLs",
        "https://www.infosys.com/newsroom.html",
    )


@cl.action_callback("view_sources")
async def view_sources(action):
    await cl.Message(
        content=f"Current research sources:\n\n{get_source_summary()}",
        actions=get_source_actions(),
    ).send()


@cl.action_callback("clear_sources")
async def clear_sources(action):
    cl.user_session.set("pdf_path", "")
    cl.user_session.set("investor_urls", "")
    cl.user_session.set("news_urls", "")
    cl.user_session.set("waiting_for_urls", False)
    cl.user_session.set("url_source_type", "")

    await cl.Message(
        content="Sources cleared. Upload a PDF report or add URLs to start a new research run.",
        actions=get_source_actions(),
    ).send()


# Save a PDF attached in Chainlit and return its local path.
def get_attached_pdf_path(message):
    for element in message.elements:
        element_name = getattr(element, "name", "uploaded.pdf")
        element_mime = getattr(element, "mime", "")
        element_path = getattr(element, "path", "")

        if element_mime == "application/pdf" or element_name.lower().endswith(".pdf"):
            source_path = Path(element_path)
            target_path = UPLOAD_DIR / element_name
            target_path.write_bytes(source_path.read_bytes())
            return str(target_path)

    return ""


@cl.on_message
async def on_message(message: cl.Message):
    text = message.content.strip()

    if cl.user_session.get("waiting_for_urls", False):
        source_type = cl.user_session.get("url_source_type") or "investor_urls"
        cl.user_session.set(source_type, text)
        cl.user_session.set("waiting_for_urls", False)
        cl.user_session.set("url_source_type", "")
        await cl.Message(
            content=(
                "URL source saved.\n\n"
                f"{get_source_summary()}\n\n"
                "Now ask your research question in the chat."
            ),
            actions=get_source_actions(),
        ).send()
        return

    api_key = cl.user_session.get("openai_api_key") or os.getenv("OPENAI_API_KEY", "")
    api_key = api_key.strip()
    if not api_key:
        await cl.Message(
            content=(
                "Please add your OpenAI API key from the settings panel first.\n\n"
                "You can also set it in terminal before starting Chainlit."
            )
        ).send()
        return

    question = text
    if not question:
        await cl.Message(content="Please enter a question before running the research pipeline.").send()
        return

    pdf_path = get_attached_pdf_path(message) or cl.user_session.get("pdf_path", "")
    url_text = ",".join(
        [
            cl.user_session.get("investor_urls", ""),
            cl.user_session.get("news_urls", ""),
        ]
    )
    urls = [url.strip() for url in url_text.split(",") if url.strip()]

    answer_style = cl.user_session.get("answer_style", "Balanced")
    if answer_style == "Brief":
        question = question + "\n\nAnswer style: keep it concise and decision-focused."
    elif answer_style == "Detailed":
        question = question + "\n\nAnswer style: give a detailed analyst-style explanation."

    activity_message = cl.Message(content="## Agent Activity\n")
    await activity_message.send()

    step_counter = {"value": 0}

    async def show_progress(step):
        step_counter["value"] += 1
        await activity_message.stream_token(f"{step_counter['value']}. {step}\n")

    try:
        result = await run_research_pipeline_live(
            question=question,
            pdf_path=pdf_path,
            urls=urls,
            api_key=api_key,
            progress_callback=show_progress,
        )
    except Exception as error:
        error_text = str(error)
        if "Connection error" in error_text:
            error_text = (
                "Connection error while calling the OpenAI API.\n\n"
                "Check these:\n"
                "1. Internet connection is working.\n"
                "2. VPN/proxy/firewall is not blocking api.openai.com.\n"
                "3. OpenAI API key is pasted correctly in settings, without extra spaces.\n"
                "4. API billing/credits are active.\n"
                "5. OpenAI service is not temporarily down.\n\n"
                "After checking, click View Sources and ask the question again."
            )

        await cl.Message(
            content=(
                "The research pipeline stopped with an error:\n\n"
                f"```text\n{error_text}\n```"
            )
        ).send()
        return

    await cl.Message(content="## Answer\n" + result["answer"]).send()
    await cl.Message(content="## Research Brief\n" + result["summary"]).send()
