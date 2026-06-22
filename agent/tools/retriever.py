import chromadb
from agent.tools.embedder import jina_ef

# Connect to the local ChromaDB database
chroma_client = chromadb.PersistentClient(path="./chroma_db")

def retrieve_context(question: str, repo_name: str, top_n: int = 3):
    """Searches the ChromaDB vector store for relevant code chunks."""
    try:
        # Use the Cloud Jina Embedder
        collection = chroma_client.get_collection(
            name=repo_name,
            embedding_function=jina_ef
        )
        
        results = collection.query(
            query_texts=[question],
            n_results=top_n
        )
        
        context_chunks = []
        if results['documents'] and len(results['documents']) > 0:
            for i in range(len(results['documents'][0])):
                doc = results['documents'][0][i]
                meta = results['metadatas'][0][i] if results['metadatas'] else {}
                context_chunks.append(("unknown_id", doc, meta))
                
        return context_chunks
    except Exception as e:
        print(f"Error retrieving context (Maybe repo not indexed?): {e}")
        return []