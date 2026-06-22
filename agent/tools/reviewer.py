import os
import urllib.request
from groq import Groq

def generate_pr_review(repo_name: str, pr_number: int):
    """Fetches a PR diff and uses Groq to generate a code review in the background."""
    print(f"--- Starting Background PR Review for {repo_name} #{pr_number} ---")
    
    try:
        # 1. Fetch the raw PR diff from GitHub
        diff_url = f"https://github.com/{repo_name}/pull/{pr_number}.diff"
        req = urllib.request.Request(diff_url)
        
        with urllib.request.urlopen(req) as response:
            diff_text = response.read().decode('utf-8')

        # 2. Truncate diff if it's absurdly large so we don't break the API
        if len(diff_text) > 20000:
            diff_text = diff_text[:20000] + "\n... [Diff truncated for length]"

        # 3. Use Groq to review the code instead of local Ollama
        client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        system_prompt = "You are an expert AI code reviewer. Analyze this GitHub PR diff and point out bugs, security issues, or code improvements."
        
        response = client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Please review this PR diff:\n\n{diff_text}"}
            ],
            model="llama-3.1-70b-versatile",
        )
        
        review = response.choices[0].message.content
        print(f"✅ Review completed for {repo_name} #{pr_number}!")
        print(review) # In the future, we can send this directly back to GitHub!
        
        return review
        
    except Exception as e:
        print(f"❌ Error generating review: {e}")
        return None