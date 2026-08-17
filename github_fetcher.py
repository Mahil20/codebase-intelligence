import requests
import base64

def parse_github_url(repo_url: str):
    # "https://github.com/owner/repo" -> ("owner", "repo")
    clean = repo_url.rstrip("/").removesuffix(".git")
    parts = repo_url.rstrip("/").split("/")
    owner = parts[-2]
    repo = parts[-1]
    return owner, repo

def fetch_repo_files(repo_url: str):
    owner, repo = parse_github_url(repo_url)
    
    # Step 1: get the full file tree
    tree_url = f"https://api.github.com/repos/{owner}/{repo}/git/trees/HEAD?recursive=1"
    response = requests.get(tree_url)
    
    if response.status_code != 200:
        raise Exception(f"Could not fetch repo: {response.status_code}")
    
    tree = response.json().get("tree", [])
    
    # Step 2: filter to code files only (skip images, lock files, etc.)
    CODE_EXTENSIONS = [".py", ".js", ".ts", ".html", ".css", ".md", ".json", ".txt"]
    code_files = [
        item for item in tree
        if item["type"] == "blob" and any(item["path"].endswith(ext) for ext in CODE_EXTENSIONS)
    ]
    
    # Step 3: fetch content of each file
    results = []
    for file in code_files[:50]:  # limit to 50 files to avoid rate limiting
        content_url = f"https://api.github.com/repos/{owner}/{repo}/contents/{file['path']}"
        content_response = requests.get(content_url)
        
        if content_response.status_code != 200:
            continue
        
        data = content_response.json()
        
        # GitHub returns content as base64 encoded string
        encoded_content = data.get("content", "")
        decoded_content = base64.b64decode(encoded_content).decode("utf-8", errors="ignore")
        
        results.append({
            "file_name": file["path"],
            "content": decoded_content
        })
    
    return results