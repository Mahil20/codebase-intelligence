import requests
import base64
import os

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
HEADERS = {"Authorization": f"Bearer {GITHUB_TOKEN}"} if GITHUB_TOKEN else {}

def parse_github_url(repo_url: str):
    clean = repo_url.rstrip("/").removesuffix(".git")
    parts = clean.split("/")
    owner = parts[-2]
    repo = parts[-1]
    return owner, repo

def fetch_repo_files(repo_url: str):
    owner, repo = parse_github_url(repo_url)

    # tree_url = f"https://api.github.com/repos/{owner}/{repo}/git/trees/HEAD?recursive=1"
    # response = requests.get(tree_url, headers=HEADERS)

    # if response.status_code != 200:
    #     raise Exception(f"Could not fetch repo: {response.status_code}")

    # tree = response.json().get("tree", [])


    tree_url = f"https://api.github.com/repos/{owner}/{repo}/git/trees/HEAD?recursive=1"
    response = requests.get(tree_url, headers=HEADERS, timeout=15)

    # if the token is bad, retry without it (works for public repos)
    if response.status_code == 401 and HEADERS:
        response = requests.get(tree_url, timeout=15)

    if response.status_code != 200:
        raise Exception(
            f"Could not fetch repo: {response.status_code} - {response.text[:200]}"
        )

    tree = response.json().get("tree", [])



    CODE_EXTENSIONS = [".py", ".js", ".ts", ".html", ".css", ".md", ".json", ".txt"]
    code_files = [
        item for item in tree
        if item["type"] == "blob" and any(item["path"].endswith(ext) for ext in CODE_EXTENSIONS)
    ]

    results = []
    for file in code_files[:50]:
        content_url = f"https://api.github.com/repos/{owner}/{repo}/contents/{file['path']}"
        # content_response = requests.get(content_url, headers=HEADERS)
        content_response = requests.get(content_url, headers=HEADERS, timeout=15)
        if content_response.status_code == 401 and HEADERS:
            content_response = requests.get(content_url, timeout=15)

        if content_response.status_code != 200:
            continue

        data = content_response.json()
        encoded_content = data.get("content", "")
        decoded_content = base64.b64decode(encoded_content).decode("utf-8", errors="ignore")

        results.append({
            "file_name": file["path"],
            "content": decoded_content
        })

    return results


def github_get(url: str):
    response = requests.get(url, headers=HEADERS, timeout=15)
    if response.status_code == 401 and HEADERS:
        response = requests.get(url, timeout=15)
    return response