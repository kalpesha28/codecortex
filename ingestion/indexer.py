import os
import sys
import chromadb
from ast_chunker import extract_chunks_from_file
from chromadb.utils import embedding_functions

chroma_client = chromadb.PersistentClient(path="./chroma_db")
sentence_transformer_ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")

def index_file(file_path: str, collection):
    """Extracts chunks from a single file and stores them in the specific collection."""
    print(f"  -> Parsing {file_path}...")
    chunks = extract_chunks_from_file(file_path)
    
    if not chunks:
        return

    documents, metadatas, ids = [], [], []

    for chunk in chunks:
        embed_text = f"{chunk['language']} {chunk['chunk_type']} in {chunk['file_path']}: {chunk['chunk_name']}\n\n{chunk['content']}"
        documents.append(embed_text)
        metadatas.append({
            "chunk_name": chunk['chunk_name'],
            "file_path": chunk['file_path'],
            "chunk_type": chunk['chunk_type'],
            "start_line": chunk['start_line'],
            "end_line": chunk['end_line']
        })
        ids.append(f"{chunk['file_path']}_{chunk['chunk_name']}_{chunk['start_line']}")

    if documents:
        collection.upsert(ids=ids, documents=documents, metadatas=metadatas)

def index_directory(directory_path: str):
    """Creates a unique database collection for the repo and indexes all .py files inside it."""
    # Extract the name of the folder (e.g. "Hello-World")
    repo_name = os.path.basename(os.path.normpath(directory_path))
    
    # Create a completely isolated database collection for this specific repo
    collection = chroma_client.get_or_create_collection(
        name=repo_name,
        embedding_function=sentence_transformer_ef
    )
    
    print(f"--- Created Isolated Database Collection: {repo_name} ---")
    
    # Loop through EVERY file in the downloaded repository
    for root, _, files in os.walk(directory_path):
        for file in files:
            if file.endswith((".py", ".js", ".ts", ".jsx", ".tsx")):
                file_path = os.path.join(root, file)
                index_file(file_path, collection)
    
    print(f"\n✅ Total chunks stored for {repo_name}: {collection.count()}")

if __name__ == "__main__":
    # Now it accepts a folder path from the terminal command!
    if len(sys.argv) > 1:
        target_directory = sys.argv[1]
        index_directory(target_directory)
    else:
        print("Please provide a directory path.")