https://github.com/user-attachments/assets/168e7bb0-79d4-4f77-8fd1-ddef2bf254ae



**CodeCortex** 🧠

CodeCortex is an intelligent, AI-powered codebase analysis agent that allows developers to interact with complex repositories using natural language. Built as an end-to-end RAG (Retrieval-Augmented Generation) pipeline, it maps out repositories, indexes semantic relationships, and provides deep insights into code architecture.

🚀 Features
Semantic Code Chunking: Uses Tree-sitter to perform AST-based parsing, allowing the AI to understand the structure of classes, functions, and React components rather than treating code as plain text.
Efficient Retrieval: Uses ChromaDB for high-performance vector storage and retrieval.
Context-Aware Chat: Built with a custom FastAPI backend that re-ranks code segments to ensure the LLM receives the most relevant context.
Cross-Language Support: Robust parsing for Python, JavaScript, TypeScript, JSX, and TSX.
Isolated Indexing: Creates unique, isolated database collections for every repository synced.

🛠 Tech Stack
LLM Engine: Llama 3.2 (via Ollama)
Embeddings: all-MiniLM-L6-v2 (Sentence-Transformers)
Backend: FastAPI, Python
Frontend: Next.js, Tailwind CSS
Vector DB: ChromaDB
Parsing: Tree-sitter (AST-based chunking)

🏗 Architecture
Ingestion Layer: Clones a target repository and iterates through supported file extensions.
AST Chunker: Uses Tree-sitter grammars to dissect source code into semantically meaningful units (functions, classes, components).
Embedding Pipeline: Converts code chunks into high-dimensional vectors and stores them in localized ChromaDB collections.
Query Engine: Performs similarity searches and re-ranking to deliver precise answers regarding project architecture, bug hunting, and code logic.

⚙️ Setup
Clone the repo:
git clone [https://github.com/kalpesha28/codecortex.git](https://github.com/kalpesha28/codecortex.git)
cd codecortex

Install dependencies:
pip install -r requirements.txt
cd frontend && npm install

Run the Backend:
python -m agent.server

Run the Frontend:
cd frontend && npm run dev


📈 Future Roadmap
Cloud Migration: Integrating Groq API and Cohere Embeddings to enable blazingly fast ingestion for massive repositories.
Background Jobs: Implementing task queues (Celery/Redis) for asynchronous repository processing.
GitHub Integration: Direct PR review automation via webhooks.

Developed by Kalpesha Saner
