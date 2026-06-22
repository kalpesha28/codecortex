import os
import shutil
import subprocess
import requests
import urllib.request
import chromadb
from pydantic import BaseModel
from fastapi import FastAPI, Request, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from groq import Groq

# Import your custom tools
from agent.tools.reviewer import generate_pr_review
from agent.tools.retriever import retrieve_context
from agent.tools.embedder import jina_ef

# Initialize Groq for lightning-fast cloud LLM generation
groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# Connect to local ChromaDB (Render will recreate this on spin-up)
chroma_client = chromadb.PersistentClient(path="./chroma_db")

# --- PR Ingestion Logic ---
def index_pull_request(pr_url: str):
    clean_url = pr_url.rstrip('/')
    diff_url = clean_url + ".diff"

    try:
        print(f"--- Fetching PR Diff from: {diff_url} ---")
        req = urllib.request.Request(diff_url)
        with urllib.request.urlopen(req) as response:
            diff_text = response.read().decode('utf-8')
    except Exception as e:
        return False, f"Failed to download PR. Error: {str(e)}"

    parts = clean_url.split("/")
    repo_name = parts[-3]
    pr_num = parts[-1]
    collection_name = f"{repo_name}-pr-{pr_num}"

    # Use the Cloud Jina Embedding Function
    collection = chroma_client.get_or_create_collection(
        name=collection_name,
        embedding_function=jina_ef
    )

    file_diffs = diff_text.split("diff --git")
    documents, metadatas, ids = [], [], []

    for i, f_diff in enumerate(file_diffs[1:]):
        file_lines = f_diff.split("\n")
        file_name = f"File_{i}"
        for line in file_lines:
            if line.startswith("+++ b/"):
                file_name = line.replace("+++ b/", "")
                break

        documents.append(f"Changes in file {file_name}:\n{f_diff}")
        metadatas.append({"file_name": file_name, "type": "pr_diff"})
        ids.append(f"pr_{pr_num}_{file_name}_{i}")

    if documents:
        collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
        return True, collection_name
    else:
        return False, "No code changes found in this PR."

# --- FastAPI App Setup ---
class RepoRequest(BaseModel):
    github_url: str

class PRRequest(BaseModel):
    pr_url: str

class ChatRequest(BaseModel):
    question: str
    repo_name: str

app = FastAPI(title="CodeCortex Cloud API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"status": "online", "agent": "CodeCortex Groq Backend Active"}

@app.post("/webhook")
async def github_webhook(request: Request, background_tasks: BackgroundTasks):
    payload = await request.json()
    if "pull_request" not in payload:
        return {"message": "Event ignored"}
    
    action = payload.get("action")
    repo_name = payload.get("repository", {}).get("full_name")
    pr_number = payload.get("number")

    if action in ["opened", "synchronize"]:
        background_tasks.add_task(generate_pr_review, repo_name, pr_number)
        return {"status": "Review triggered in background"}
    return {"status": f"Ignored Action: {action}"}

@app.post("/ingest")
async def ingest_dynamic_repo(payload: RepoRequest):
    url = payload.github_url
    repo_name = url.split("/")[-1].replace(".git", "")
    clone_path = f"./downloaded_repos/{repo_name}"

    if os.path.exists(clone_path):
        shutil.rmtree(clone_path)

    subprocess.run(["git", "clone", url, clone_path])
    subprocess.run(["python3", "ingestion/indexer.py", clone_path])

    return {"status": "success", "message": f"Successfully downloaded and memorized {repo_name}!"}

@app.post("/ingest-pr")
async def ingest_pull_request(payload: PRRequest):
    success, result_or_name = index_pull_request(payload.pr_url)
    if success:
        return {"status": "success", "repo_name": result_or_name, "message": "Successfully indexed PR!"}
    else:
        return {"status": "error", "message": result_or_name}
    
@app.post("/chat")
async def chat_with_repo(payload: ChatRequest):
    question = payload.question
    repo_name = payload.repo_name
    
    context_chunks = retrieve_context(question, repo_name=repo_name, top_n=3)
    context_str = "\n".join([f"File: {c[2].get('file_path', c[2].get('file_name', 'Unknown'))}\n{c[1]}" for c in context_chunks])
    
    system_prompt = f"""You are an expert AI software engineer analyzing the {repo_name} repository. 
    Answer the user's question about the codebase using ONLY the provided context. 
    Quote file names in your answer. Keep it helpful and concise."""
    
    # Using GROQ instead of Ollama!
    try:
        response = groq_client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Code Context:\n{context_str}\n\nUser Question:\n{question}"}
            ],
            model="llama-3.1-70b-versatile",
        )
        return {"answer": response.choices[0].message.content}
    except Exception as e:
        return {"answer": f"Error generating response: {str(e)}"}

# --- Render Server Binding ---
if __name__ == "__main__":
    import uvicorn
    # Dynamically grab the port Render assigns, default to 8000 for local dev
    port = int(os.environ.get("PORT", 8000))
    # 0.0.0.0 exposes the server to Render's internal routing
    uvicorn.run(app, host="0.0.0.0", port=port)