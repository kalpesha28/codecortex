<div align="center">

# CodeCortex
### Architectural Intelligence for GitHub Repositories.

[![Watch Demo](https://img.shields.io/badge/Watch-Demo_Video-blue?style=for-the-badge&logo=youtube)](#)
[![Stack](https://img.shields.io/badge/Stack-Next.js_|_FastAPI_|_ChromaDB-black?style=for-the-badge)](#)
[![License](https://img.shields.io/badge/license-MIT-black?style=for-the-badge)](#)

<br/>

<img src="https://github.com/user-attachments/assets/168e7bb0-79d4-4f77-8fd1-ddef2bf254ae" alt="CodeCortex Demo" width="85%" style="border-radius: 12px; box-shadow: 0px 4px 15px rgba(0,0,0,0.1);" />

<br/>
<br/>

> *The best interfaces feel inevitable — like they couldn't have been built any other way.*

</div>

<br/>

## ✦ The Vision
Manual codebase navigation is slow and context-poor. CodeCortex is an intelligent, end-to-end Retrieval-Augmented Generation (RAG) pipeline that maps out repositories and indexes semantic relationships. It empowers developers to interact with complex code architectures, hunt bugs, and query project logic using entirely natural language.

---

## ✦ Core Innovations

**1. Semantic Code Chunking**
Moves beyond fragile plain-text analysis by utilizing **Tree-sitter** for strict AST-based parsing. This allows the AI to natively understand the nested structure of classes, functions, and React components.

**2. Context-Aware Query Engine**
Built on a custom **FastAPI** backend that dynamically re-ranks code segments. This ensures the LLM receives the absolute most relevant context before generating architectural insights.

**3. Isolated High-Performance Indexing**
Automatically provisions unique, localized vector collections per repository synced via **ChromaDB**, ensuring strict data isolation and rapid similarity search.

**4. Cross-Language Robustness**
Engineered with comprehensive, out-of-the-box parsing support for Python, JavaScript, TypeScript, JSX, and TSX environments.

<br/>

## ✦ The Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **LLM Engine** | Llama 3.2 (via Ollama) | Core reasoning and natural language generation |
| **Embeddings** | all-MiniLM-L6-v2 | High-dimensional vector encoding |
| **Frontend** | Next.js, Tailwind CSS | Sleek, minimalist developer interface |
| **Backend** | FastAPI, Python | High-speed asynchronous data routing |
| **Vector DB** | ChromaDB | Isolated semantic relationship retrieval |
| **Parsing** | Tree-sitter | AST-based codebase dissection |

<br/>

## ✦ Developer Experience

<details>
<summary><b>Click to expand setup instructions</b></summary>
<br/>

**1. Clone the environment**
```bash
git clone [https://github.com/kalpesha28/codecortex.git](https://github.com/kalpesha28/codecortex.git)
cd codecortex

```

**2. Provision dependencies**

```bash
pip install -r requirements.txt
cd frontend && npm install

```

**3. Initialize the Backend Engine**

```bash
python -m agent.server

```

**4. Launch the Interface**

```bash
cd frontend && npm run dev

```

---

## ✦ Future Roadmap

* **Cloud Migration:** Integrating Groq API and Cohere Embeddings to enable blazingly fast ingestion for massive, enterprise-scale repositories.
* **Background Jobs:** Implementing task queues (Celery/Redis) for asynchronous repository processing without blocking the main thread.
* **GitHub Native:** Direct PR review automation and inline insights triggered via standard GitHub webhooks.
