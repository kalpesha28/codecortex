# import os
# import shutil
# import subprocess
# from pydantic import BaseModel
# from fastapi import FastAPI, Request, BackgroundTasks, HTTPException
# from agent.tools.reviewer import generate_pr_review
# import ollama
# from agent.tools.retriever import retrieve_context
# from fastapi.middleware.cors import CORSMiddleware
# import urllib.request
# import chromadb
# from chromadb.utils import embedding_functions

# # Connect to our local ChromaDB
# chroma_client = chromadb.PersistentClient(path="./chroma_db")
# sentence_transformer_ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")

# def index_pull_request(pr_url: str):
#     """Downloads a PR diff from GitHub, splits it by file, and indexes it."""
    
#     # 1. GitHub Magic Trick: Add .diff to get the raw text changes
#     # Ensure there's no trailing slash, then append .diff
#     clean_url = pr_url.rstrip('/')
#     diff_url = clean_url + ".diff"

#     try:
#         print(f"--- Fetching PR Diff from: {diff_url} ---")
#         req = urllib.request.Request(diff_url)
#         with urllib.request.urlopen(req) as response:
#             diff_text = response.read().decode('utf-8')
#     except Exception as e:
#         return False, f"Failed to download PR. Make sure it is a public GitHub PR link. Error: {str(e)}"

#     # 2. Generate a unique database name for this PR (e.g., "react-pr-30000")
#     parts = clean_url.split("/")
#     repo_name = parts[-3]  # The repo name is 3rd from the end
#     pr_num = parts[-1]     # The PR number is at the very end
#     collection_name = f"{repo_name}-pr-{pr_num}"

#     # Create the isolated PR collection
#     collection = chroma_client.get_or_create_collection(
#         name=collection_name,
#         embedding_function=sentence_transformer_ef
#     )

#     # 3. Split the massive diff text into individual files
#     # Git diffs always separate files using "diff --git"
#     file_diffs = diff_text.split("diff --git")
#     documents = []
#     metadatas = []
#     ids = []

#     for i, f_diff in enumerate(file_diffs[1:]):  # Skip the first empty split
#         file_lines = f_diff.split("\n")
        
#         # Extract the file name (e.g., "a/src/App.tsx b/src/App.tsx")
#         file_name = f"File_{i}"
#         for line in file_lines:
#             if line.startswith("+++ b/"):
#                 file_name = line.replace("+++ b/", "")
#                 break

#         # Save the file changes to ChromaDB
#         documents.append(f"Changes in file {file_name}:\n{f_diff}")
#         metadatas.append({"file_name": file_name, "type": "pr_diff"})
#         ids.append(f"pr_{pr_num}_{file_name}_{i}")

#     if documents:
#         collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
#         print(f"✅ Successfully indexed {len(documents)} changed files into {collection_name}")
#         return True, collection_name
#     else:
#         return False, "No code changes found in this PR."

# class RepoRequest(BaseModel):
#     github_url: str

# class PRRequest(BaseModel):
#     pr_url: str

# class ChatRequest(BaseModel):
#     question: str
#     repo_name: str

# app = FastAPI(title="Codebase Agent Autopilot Server")
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"], # Allows any frontend to connect
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# @app.get("/")
# def read_root():
#     return {"status": "online", "agent": "Llama 3.2 PR Reviewer"}

# @app.post("/webhook")
# async def github_webhook(request: Request, background_tasks: BackgroundTasks):
#     # 1. Parse the incoming JSON data from GitHub
#     payload = await request.json()
    
#     # 2. Check if this event is about a Pull Request
#     if "pull_request" not in payload:
#         return {"message": "Event ignored (Not a Pull Request event)"}
    
#     action = payload.get("action")
#     repo_name = payload.get("repository", {}).get("full_name")
#     pr_number = payload.get("number")

#     print(f"--- Webhook Received: PR #{pr_number} on {repo_name} was '{action}' ---")

#     # 3. Only trigger the AI if a PR is newly opened or updated with new code
#     if action in ["opened", "synchronize"]:
#         print(f"Queueing local Llama 3.2 review for {repo_name} #{pr_number}...")
        
#         # We run this as a background task so GitHub doesn't time out while Llama is thinking
#         background_tasks.add_task(generate_pr_review, repo_name, pr_number)
        
#         return {"status": "Review triggered in background"}
    
#     return {"status": f"Event ignored (Action '{action}' does not require review)"}

# @app.post("/ingest")
# async def ingest_dynamic_repo(payload: RepoRequest):
#     url = payload.github_url

#     # Extract the name from the URL (e.g., "react" from ".../facebook/react")
#     repo_name = url.split("/")[-1].replace(".git", "")
#     clone_path = f"./downloaded_repos/{repo_name}"

#     # 1. Delete the folder if we already downloaded it previously
#     if os.path.exists(clone_path):
#         shutil.rmtree(clone_path)

#     print(f"--- Downloading new repository: {repo_name} ---")

#     # 2. Download the code from GitHub to your laptop
#     subprocess.run(["git", "clone", url, clone_path])

#     # 3. Tell your existing indexer to read this new folder
#     print(f"--- Indexing {repo_name} into ChromaDB ---")
#     subprocess.run(["python3", "ingestion/indexer.py", clone_path])

#     return {"status": "success", "message": f"Successfully downloaded and memorized {repo_name}!"}

# @app.post("/ingest-pr")
# async def ingest_pull_request(payload: PRRequest):
#     pr_url = payload.pr_url

#     # Use the tool you just built!
#     success, result_or_name = index_pull_request(pr_url)

#     if success:
#         # result_or_name contains the unique collection name (e.g., "react-pr-123")
#         return {"status": "success", "repo_name": result_or_name, "message": f"Successfully indexed Pull Request changes!"}
#     else:
#         # result_or_name contains the error message
#         return {"status": "error", "message": result_or_name}
    

# @app.post("/chat")
# async def chat_with_repo(payload: ChatRequest):
#     question = payload.question
#     repo_name = payload.repo_name # <--- Extract it from the frontend request
    
#     print(f"--- Searching {repo_name} codebase for: {question} ---")
    
#     # Pass the repo_name into the retriever!
#     context_chunks = retrieve_context(question, repo_name=repo_name, top_n=3)
    
#     # Format the chunks so the AI can read them
#     context_str = "\n".join([f"File: {c[2].get('file_path', c[2].get('file_name', 'Unknown'))}\n{c[1]}" for c in context_chunks])
#     system_prompt = f"""You are an expert AI software engineer analyzing the {repo_name} repository. 
#     Answer the user's question about the codebase using ONLY the provided context. 
#     Quote file names in your answer. Keep it helpful and concise."""
    
#     print("--- Thinking (Llama 3.2 is generating the answer)... ---")
#     response = ollama.chat(model='llama3.2', messages=[
#         {'role': 'system', 'content': system_prompt},
#         {'role': 'user', 'content': f"Code Context:\n{context_str}\n\nUser Question:\n{question}"}
#     ])
    
#     return {"answer": response['message']['content']}

# if __name__ == "__main__":
#     import uvicorn
#     # Run the server locally on port 8000
#     uvicorn.run(app, host="0.0.0.0", port=8000)



import os
from groq import Groq

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def generate_llm_response(prompt):
    chat_completion = client.chat.completions.create(
        messages=[{"role": "user", "content": prompt}],
        model="llama-3.1-70b-versatile", # Much smarter than the local model!
    )
    return chat_completion.choices[0].message.content