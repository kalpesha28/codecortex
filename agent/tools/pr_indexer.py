import urllib.request
import chromadb
from chromadb.utils import embedding_functions
import ssl 


# Connect to our local ChromaDB
chroma_client = chromadb.PersistentClient(path="./chroma_db")
sentence_transformer_ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")

def index_pull_request(pr_url: str):
    """Downloads a PR diff from GitHub, splits it by file, and indexes it."""
    
    # 1. GitHub Magic Trick: Add .diff to get the raw text changes
    # Ensure there's no trailing slash, then append .diff
    clean_url = pr_url.rstrip('/')
    diff_url = clean_url + ".diff"

   
        
    # Create an unverified SSL context
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    try:
       print(f"--- Fetching PR Diff from: {diff_url} ---")
       req = urllib.request.Request(diff_url)
       # Pass the context into urlopen!
       with urllib.request.urlopen(req, context=ctx) as response:
        diff_text = response.read().decode('utf-8') 

        req = urllib.request.Request(diff_url)
        with urllib.request.urlopen(req) as response:
            diff_text = response.read().decode('utf-8')
    except Exception as e:
        return False, f"Failed to download PR. Make sure it is a public GitHub PR link. Error: {str(e)}"

    # 2. Generate a unique database name for this PR (e.g., "react-pr-30000")
    parts = clean_url.split("/")
    repo_name = parts[-3]  # The repo name is 3rd from the end
    pr_num = parts[-1]     # The PR number is at the very end
    collection_name = f"{repo_name}-pr-{pr_num}"

    # Create the isolated PR collection
    collection = chroma_client.get_or_create_collection(
        name=collection_name,
        embedding_function=sentence_transformer_ef
    )

    # 3. Split the massive diff text into individual files
    # Git diffs always separate files using "diff --git"
    file_diffs = diff_text.split("diff --git")
    documents = []
    metadatas = []
    ids = []

    for i, f_diff in enumerate(file_diffs[1:]):  # Skip the first empty split
        file_lines = f_diff.split("\n")
        
        # Extract the file name (e.g., "a/src/App.tsx b/src/App.tsx")
        file_name = f"File_{i}"
        for line in file_lines:
            if line.startswith("+++ b/"):
                file_name = line.replace("+++ b/", "")
                break

        # Save the file changes to ChromaDB
        documents.append(f"Changes in file {file_name}:\n{f_diff}")
        metadatas.append({"file_name": file_name, "type": "pr_diff"})
        ids.append(f"pr_{pr_num}_{file_name}_{i}")

    if documents:
        collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
        print(f"✅ Successfully indexed {len(documents)} changed files into {collection_name}")
        return True, collection_name
    else:
        return False, "No code changes found in this PR."