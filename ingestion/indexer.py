import os
import sys
import chromadb

# Add the root directory to Python's path so we can import our embedder
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from agent.tools.embedder import jina_ef

# Import your AST chunker correctly
from ingestion.ast_chunker import extract_chunks_from_file 

chroma_client = chromadb.PersistentClient(path="./chroma_db")

def index_repository(repo_path: str):
    repo_name = os.path.basename(repo_path.rstrip('/'))
    print(f"--- Indexing {repo_name} using Jina Cloud Embeddings ---")
    
    # Use the Cloud Jina Embedder
    collection = chroma_client.get_or_create_collection(
        name=repo_name,
        embedding_function=jina_ef
    )
    
    documents = []
    metadatas = []
    ids = []
    
    chunk_id_counter = 0
    
    # Walk through the repository files
    for root, _, files in os.walk(repo_path):
        if ".git" in root or "node_modules" in root:
            continue
            
        for file in files:
            if file.endswith(('.py', '.js', '.jsx', '.ts', '.tsx')):
                file_path = os.path.join(root, file)
                try:
                    # Break the code into chunks
                    chunks = extract_chunks_from_file(file_path) 
                    
                    for chunk in chunks:
                        # Extract the correct dictionary keys based on your AST chunker
                        documents.append(chunk['content'])
                        metadatas.append({
                            "file_name": file, 
                            "file_path": file_path, 
                            "type": chunk.get('chunk_type', 'code'),
                            "chunk_name": chunk.get('chunk_name', 'Unknown')
                        })
                        ids.append(f"chunk_{chunk_id_counter}")
                        chunk_id_counter += 1
                        
                except Exception as e:
                    print(f"Failed to process {file_path}: {e}")
                    
    # Batch upsert to Chroma (Jina API handles ~100 items per request safely)
    batch_size = 50
    for i in range(0, len(documents), batch_size):
        end = min(i + batch_size, len(documents))
        collection.upsert(
            documents=documents[i:end],
            metadatas=metadatas[i:end],
            ids=ids[i:end]
        )
        print(f"Indexed batch {i} to {end} / {len(documents)}...")
        
    print(f"✅ Successfully indexed {len(documents)} chunks for {repo_name}!")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python -m ingestion.indexer <repo_path>")
        sys.exit(1)
    index_repository(sys.argv[1])