import os
from dotenv import load_dotenv
from github import Github

# Load our environment variables to get the GITHUB_TOKEN
load_dotenv()
github_token = os.getenv("GITHUB_TOKEN")

# Initialize the GitHub client
gh = Github(github_token)

def get_pr_diff(repo_name: str, pr_number: int) -> str:
    """
    Fetches the raw diff (the additions and deletions) of a Pull Request.
    This is what we will feed into the LLM alongside the ChromaDB context.
    """
    print(f"Fetching diff for {repo_name} PR #{pr_number}...")
    repo = gh.get_repo(repo_name)
    pr = repo.get_pull(pr_number)
    
    diff_text = f"Diff for PR #{pr_number}:\n\n"
    
    # Iterate through every file changed in the PR
    for file in pr.get_files():
        diff_text += f"File: {file.filename} (Status: {file.status})\n"
        if file.patch:
            # The 'patch' contains the actual + and - lines of code
            diff_text += f"```diff\n{file.patch}\n```\n\n"
        else:
            diff_text += "No patch available.\n\n"
            
    return diff_text

def post_pr_comment(repo_name: str, pr_number: int, comment_body: str):
    """Posts the structured agent review back to the Pull Request."""
    print(f"Posting review to {repo_name} PR #{pr_number}...")
    repo = gh.get_repo(repo_name)
    pr = repo.get_pull(pr_number)
    
    # Create a comment on the PR timeline
    pr.create_issue_comment(comment_body)
    print("Comment posted successfully!")

# --- Quick Test Block ---
if __name__ == "__main__":
    print("Testing GitHub Authentication...\n")
    try:
        # Simply fetching the authenticated user to verify the token works
        user = gh.get_user()
        print(f"Success! Authenticated as GitHub User: {user.login}")
        print("Your agent has authorization to interact with GitHub.")
    except Exception as e:
        print(f"GitHub Auth failed. Check your token in the .env file.\nError: {e}")