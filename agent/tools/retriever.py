import chromadb
from chromadb.utils import embedding_functions
from sentence_transformers import CrossEncoder

sentence_transformer_ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
chroma_client = chromadb.PersistentClient(path="./chroma_db")

print("Loading Cross-Encoder re-ranking model...")
reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")

def retrieve_context(query: str, repo_name: str, top_n: int = 4):
    """Retrieves the most relevant code chunks from a SPECIFIC repository's database."""
    
    try:
        # Dynamically grab the exact database folder for the requested repo
        collection = chroma_client.get_collection(
            name=repo_name,
            embedding_function=sentence_transformer_ef
        )
    except Exception as e:
        print(f"Error: Database collection for {repo_name} does not exist yet.")
        return []

    # Stage 1: Quick vector search
    results = collection.query(query_texts=[query], n_results=8)
    
    if not results or not results['documents'] or len(results['documents'][0]) == 0:
        return []
    
    documents = results['documents'][0]
    metadatas = results['metadatas'][0]
    
    # Stage 2: Cross-encoder re-ranking
    pairs = [[query, doc] for doc in documents]
    scores = reranker.predict(pairs)
    
    scored_chunks = list(zip(scores, documents, metadatas))
    scored_chunks.sort(key=lambda x: x[0], reverse=True)
    
    return scored_chunks[:top_n]