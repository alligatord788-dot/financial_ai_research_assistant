import os
from pathlib import Path

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
import uvicorn

from pipeline import run_research_pipeline
from tools import UPLOAD_DIR


app = FastAPI()

CURRENT_PDF_PATH = ""
CURRENT_URLS = ""


HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <title>Financial AI Research Assistant</title>
    <style>
        * { box-sizing: border-box; }
        body {
            margin: 0;
            font-family: Inter, Arial, sans-serif;
            background: #111318;
            color: #eef2ff;
        }
        .layout {
            min-height: 100vh;
            display: grid;
            grid-template-columns: 1fr 360px;
        }
        .chat {
            padding: 36px 48px 140px;
            border-right: 1px solid #2b303b;
        }
        .side {
            padding: 28px;
            background: #0d0f14;
        }
        h1 {
            margin: 0 0 8px;
            font-size: 52px;
            line-height: 1.05;
            letter-spacing: 0;
        }
        .sub {
            margin: 0 0 30px;
            color: #aeb7c7;
            font-size: 18px;
            line-height: 1.6;
        }
        .status {
            padding: 14px 18px;
            background: #172033;
            border: 1px solid #2e3a4e;
            border-radius: 10px;
            color: #bcd4ff;
            margin-bottom: 22px;
        }
        .answer {
            max-width: 900px;
            white-space: pre-wrap;
            line-height: 1.65;
            font-size: 16px;
        }
        .composer {
            position: fixed;
            left: 48px;
            right: 408px;
            bottom: 28px;
            display: grid;
            grid-template-columns: auto auto 1fr auto;
            gap: 10px;
            align-items: center;
            padding: 12px;
            background: #1b1e26;
            border: 1px solid #3a404d;
            border-radius: 18px;
            box-shadow: 0 20px 80px rgba(0,0,0,0.45);
        }
        button {
            border: 1px solid #404858;
            background: #242936;
            color: #f7f9ff;
            border-radius: 12px;
            padding: 12px 16px;
            font-weight: 700;
            cursor: pointer;
        }
        button.primary {
            background: #8aa8ff;
            color: #071225;
            border-color: #8aa8ff;
        }
        input, textarea {
            width: 100%;
            background: #11141b;
            border: 1px solid #353b48;
            color: #eef2ff;
            border-radius: 12px;
            padding: 14px 16px;
            font-size: 16px;
        }
        textarea {
            resize: none;
            height: 54px;
        }
        .source-card {
            padding: 16px;
            background: #151922;
            border: 1px solid #2e3542;
            border-radius: 12px;
            margin-bottom: 12px;
            word-break: break-word;
        }
        .source-card strong {
            display: block;
            margin-bottom: 8px;
        }
        .modal-bg {
            display: none;
            position: fixed;
            inset: 0;
            background: rgba(0,0,0,0.68);
            align-items: center;
            justify-content: center;
            z-index: 20;
        }
        .modal {
            width: min(680px, 92vw);
            background: #45464c;
            border: 1px solid #5d6068;
            border-radius: 12px;
            padding: 20px;
            box-shadow: 0 30px 90px rgba(0,0,0,0.55);
        }
        .modal h2 {
            margin: 0 0 18px;
        }
        .drop {
            border: 2px dashed #a8bfff;
            background: #314a82;
            border-radius: 12px;
            padding: 34px;
            text-align: center;
            margin-bottom: 18px;
        }
        .divider {
            display: grid;
            grid-template-columns: 1fr auto 1fr;
            gap: 16px;
            align-items: center;
            color: #b9beca;
            margin: 16px 0;
        }
        .divider:before, .divider:after {
            content: "";
            height: 1px;
            background: #666a73;
        }
        .row {
            display: grid;
            grid-template-columns: 1fr auto;
            gap: 10px;
            align-items: center;
        }
        .close-row {
            display: flex;
            justify-content: space-between;
            gap: 12px;
            margin-top: 18px;
        }
        .muted {
            color: #aeb7c7;
        }
        .activity {
            color: #c8d2e5;
            font-size: 14px;
            line-height: 1.55;
        }
    </style>
</head>
<body>
    <div class="layout">
        <main class="chat">
            <h1>Financial AI Research Assistant</h1>
            <p class="sub">Upload reports, paste investor/news links, and ask natural financial research questions.</p>
            <div id="status" class="status">Add a PDF or URL source, set your API key, then ask a question.</div>
            <div id="answer" class="answer"></div>
        </main>

        <aside class="side">
            <h2>Sources</h2>
            <div class="source-card"><strong>PDF</strong><span id="pdfText">No PDF uploaded</span></div>
            <div class="source-card"><strong>URLs</strong><span id="urlText">No URL added</span></div>
            <h2>Agent Activity</h2>
            <div id="activity" class="activity">Waiting for a question.</div>
        </aside>
    </div>

    <div class="composer">
        <button onclick="openSourceModal()">+</button>
        <button onclick="openKeyModal()">⚙</button>
        <textarea id="question" placeholder="Ask me anything about your sources..."></textarea>
        <button class="primary" onclick="askQuestion()">↑</button>
    </div>

    <div id="sourceModal" class="modal-bg">
        <div class="modal">
            <h2>Add Sources</h2>
            <div class="drop">
                <input id="pdfFile" type="file" accept="application/pdf">
                <p class="muted">Upload a PDF annual report</p>
            </div>
            <div class="divider">or</div>
            <label>Upload a Link</label>
            <div class="row">
                <input id="urlInput" placeholder="Paste a link here">
                <button class="primary" onclick="saveSources()">↑</button>
            </div>
            <div class="close-row">
                <span class="muted">PDF and URL can both be added.</span>
                <button onclick="closeSourceModal()">Close</button>
            </div>
        </div>
    </div>

    <div id="keyModal" class="modal-bg">
        <div class="modal">
            <h2>API Settings</h2>
            <label>OpenAI API Key</label>
            <input id="apiKey" type="password" placeholder="Paste your OpenAI API key">
            <div class="close-row">
                <span class="muted">Saved only in this browser session.</span>
                <button class="primary" onclick="saveKey()">Save</button>
            </div>
        </div>
    </div>

    <script>
        let apiKey = localStorage.getItem("OPENAI_API_KEY") || "";
        document.getElementById("apiKey").value = apiKey;

        function openSourceModal() {
            document.getElementById("sourceModal").style.display = "flex";
        }
        function closeSourceModal() {
            document.getElementById("sourceModal").style.display = "none";
        }
        function openKeyModal() {
            document.getElementById("keyModal").style.display = "flex";
        }
        function closeKeyModal() {
            document.getElementById("keyModal").style.display = "none";
        }
        function saveKey() {
            apiKey = document.getElementById("apiKey").value.trim();
            localStorage.setItem("OPENAI_API_KEY", apiKey);
            closeKeyModal();
            document.getElementById("status").innerText = "API key saved. Add sources or ask a question.";
        }

        async function saveSources() {
            const formData = new FormData();
            const file = document.getElementById("pdfFile").files[0];
            const url = document.getElementById("urlInput").value.trim();

            if (file) formData.append("pdf_file", file);
            formData.append("urls", url);

            const response = await fetch("/sources", { method: "POST", body: formData });
            const data = await response.json();

            document.getElementById("pdfText").innerText = data.pdf || "No PDF uploaded";
            document.getElementById("urlText").innerText = data.urls || "No URL added";
            document.getElementById("status").innerText = "Sources saved. Ask your question now.";
            closeSourceModal();
        }

        async function askQuestion() {
            const question = document.getElementById("question").value.trim();
            if (!apiKey) {
                document.getElementById("status").innerText = "Please set your OpenAI API key first.";
                openKeyModal();
                return;
            }
            if (!question) {
                document.getElementById("status").innerText = "Please type a question.";
                return;
            }

            document.getElementById("status").innerText = "Running research pipeline...";
            document.getElementById("activity").innerText = "Reading sources and preparing answer...";
            document.getElementById("answer").innerText = "";

            const formData = new FormData();
            formData.append("question", question);
            formData.append("api_key", apiKey);

            const response = await fetch("/ask", { method: "POST", body: formData });
            const data = await response.json();

            if (data.error) {
                document.getElementById("status").innerText = "Error";
                document.getElementById("answer").innerText = data.error;
                return;
            }

            document.getElementById("status").innerText = "Answer ready.";
            document.getElementById("activity").innerText = data.steps.join("\\n");
            document.getElementById("answer").innerText =
                "Answer\\n\\n" + data.answer + "\\n\\nResearch Brief\\n\\n" + data.summary;
        }
    </script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def home():
    return HTML_PAGE


@app.post("/sources")
async def save_sources(urls: str = Form(""), pdf_file: UploadFile | None = File(None)):
    global CURRENT_PDF_PATH, CURRENT_URLS

    if pdf_file and pdf_file.filename:
        UPLOAD_DIR.mkdir(exist_ok=True)
        target_path = UPLOAD_DIR / pdf_file.filename
        target_path.write_bytes(await pdf_file.read())
        CURRENT_PDF_PATH = str(target_path)

    if urls.strip():
        CURRENT_URLS = urls.strip()

    return {"pdf": CURRENT_PDF_PATH, "urls": CURRENT_URLS}


@app.post("/ask")
def ask(question: str = Form(...), api_key: str = Form(...)):
    try:
        url_list = [url.strip() for url in CURRENT_URLS.split(",") if url.strip()]
        result = run_research_pipeline(
            question=question,
            pdf_path=CURRENT_PDF_PATH,
            urls=url_list,
            api_key=api_key,
        )
        return {
            "answer": result["answer"],
            "summary": result["summary"],
            "steps": result["steps"],
        }
    except Exception as error:
        return JSONResponse({"error": str(error)}, status_code=500)


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8020)
