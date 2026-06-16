import json
import ollama
from agent.tools.github_tool import get_pr_diff, post_pr_comment
from agent.tools.retriever import retrieve_context

def generate_pr_review(repo_name: str, pr_number: int):
    print(f"--- Starting Local AI PR Review for {repo_name} #{pr_number} ---")
    
    diff = get_pr_diff(repo_name, pr_number)
    if not diff.strip() or "No patch available" in diff:
        print("No actionable code changes found in this PR.")
        return

    print("Retrieving broader codebase context...")
    context_chunks = retrieve_context(diff[:500], top_n=3)
    
    context_str = "\n".join([f"File: {c[2]['file_path']}\n{c[1]}" for c in context_chunks])

    # Force the model to act as a strict JSON API
    system_prompt = """You are a senior codebase reviewer. Analyze the provided PR diff alongside the local codebase context.
    You MUST respond with a raw JSON object containing exactly these keys:
    {
      "summary": "Brief 1-sentence overview of changes",
      "issues": [
        {"severity": "low/medium/high", "file": "filename", "comment": "issue description", "suggestion": "how to fix"}
      ],
      "praise": ["One specific thing done well"],
      "test_coverage_gaps": ["One specific testing suggestion"]
    }
    If there are no issues, leave the issues array empty. Respond ONLY with valid JSON."""

    print("Llama 3.2 is analyzing the code and writing the review...")
    
    response = ollama.chat(model='llama3.2', messages=[
        {'role': 'system', 'content': system_prompt},
        {'role': 'user', 'content': f"Context:\n{context_str}\n\nPull Request Diff:\n{diff}"}
    ], format='json')

    try:
        # Parse the raw JSON string returned by the local model
        review_data = json.loads(response['message']['content'])
        
        print("Formatting review payload...")
        comment_body = f"## 🤖 Llama 3.2 PR Review\n\n**Summary:** {review_data.get('summary', 'Review complete.')}\n\n"
        
        issues = review_data.get('issues', [])
        if issues:
            comment_body += "### ⚠️ Potential Issues\n"
            for issue in issues:
                comment_body += f"- **[{str(issue.get('severity')).upper()}]** `{issue.get('file')}`: {issue.get('comment')}\n  *Suggestion:* `{issue.get('suggestion')}`\n"
                
        praise = review_data.get('praise', [])
        if praise:
            comment_body += f"\n### ✅ Architecture Praise\n- {praise[0]}\n"
            
        tests = review_data.get('test_coverage_gaps', [])
        if tests:
            comment_body += f"\n### 🧪 Testing Guidelines\n- {tests[0]}\n"

        post_pr_comment(repo_name, pr_number, comment_body)
        print("--- PR Review Posted Successfully ---")
        
    except json.JSONDecodeError:
        print("Error: The local model failed to return perfectly formatted JSON. Please try running it again.")


# --- Quick Test Block ---
if __name__ == "__main__":
    # Make sure to remove the trailing hyphen if it's a typo!
    TEST_REPO = "kalpesha28/Smart-Student-TermWork-Assessment-" 
    TEST_PR = 1 
    
    generate_pr_review(TEST_REPO, TEST_PR)
        