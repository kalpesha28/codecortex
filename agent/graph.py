import ollama
from typing import TypedDict, List
from langgraph.graph import StateGraph, START, END
from agent.tools.retriever import retrieve_context
from agent.prompts import QA_SYSTEM_PROMPT

class AgentState(TypedDict):
    question: str
    retrieved_chunks: List[dict]
    response: str

def retrieve_node(state: AgentState):
    print("--- NODE: Retrieving Codebase Context ---")
    question = state["question"]
    raw_results = retrieve_context(question, top_n=3)
    
    chunks = []
    for score, doc, meta in raw_results:
        chunks.append({
            "content": doc,
            "file_path": meta["file_path"],
            "start_line": meta["start_line"],
            "end_line": meta["end_line"]
        })
        
    return {"retrieved_chunks": chunks}

# --- New Router Function ---
def route_after_retrieval(state: AgentState):
    """Evaluates whether any relevant data was recovered from the vector database."""
    print("--- ROUTER: Checking Context Quality ---")
    if not state["retrieved_chunks"]:
        print("-> Decision: No context found. Directing to fallback path.")
        return "fallback"
    print("-> Decision: Context found! Proceeding to generate answer.")
    return "generate"

def generate_node(state: AgentState):
    print("--- NODE: Generating Citation-Backed Answer via Llama 3.2 ---")
    chunks = state["retrieved_chunks"]
    question = state["question"]
    
    context_str = ""
    for i, c in enumerate(chunks):
        context_str += f"\n--- Chunk {i+1} ({c['file_path']} Lines {c['start_line']}-{c['end_line']}) ---\n{c['content']}\n"
    
    # Construct the exact prompt
    system_message = QA_SYSTEM_PROMPT.format(context=context_str)
    
    print("Thinking...")
    # Ping your local Ollama model
    response = ollama.chat(model='llama3.2', messages=[
        {'role': 'system', 'content': system_message},
        {'role': 'user', 'content': question}
    ])
    
    actual_answer = response['message']['content']
    
    return {"response": actual_answer}

# --- New Fallback Node ---
def fallback_node(state: AgentState):
    print("--- NODE: Fallback Handling ---")
    return {"response": "I explored your local codebase index, but I couldn't find any functions or classes matching that description. Make sure the file has been parsed by your indexer script!"}

# Build the Graph
workflow = StateGraph(AgentState)

workflow.add_node("retrieve", retrieve_node)
workflow.add_node("generate", generate_node)
workflow.add_node("fallback", fallback_node)

workflow.add_edge(START, "retrieve")

# Add conditional edges from the 'retrieve' node based on our router decision
workflow.add_conditional_edges(
    "retrieve",
    route_after_retrieval,
    {
        "generate": "generate",
        "fallback": "fallback"
    }
)

workflow.add_edge("generate", END)
workflow.add_edge("fallback", END)

app = workflow.compile()

if __name__ == "__main__":
    print("Testing LangGraph Pipeline with Smart Routing...\n")
    
    # Test 1: Query that should match
    print("--- TEST 1: Valid Query ---")
    final_state_1 = app.invoke({"question": "Show me the chunking or parsing logic code."})
    print(f"\nFinal Response:\n{final_state_1['response']}\n")
    
    print("="*60)
    
    # Test 2: Query that shouldn't match anything in our DB
    print("\n--- TEST 2: Out of Scope Query ---")
    final_state_2 = app.invoke({"question": "How do I cook a perfect medium-rare steak?"})
    print(f"\nFinal Response:\n{final_state_2['response']}\n")