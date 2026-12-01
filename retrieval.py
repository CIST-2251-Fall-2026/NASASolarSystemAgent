import re
from pathlib import Path

DOCS_FOLDER = Path("Docs")

STOP_WORDS = {"the", "a", "an", "is", "are", "was", "of", "to", "in", "on", "and", "or",
              "it", "its", "what", "which", "how", "does", "do", "for", "with", "as", "by",
              "than", "that", "this", "from", "at", "be", "has", "have", "many", "much"}


def load_documents():
    """Read every NASA file in the Docs folder and return its title, URL, and text."""
    documents = []
    for path in sorted(DOCS_FOLDER.glob("*.md")):
        lines = path.read_text(encoding="utf-8").splitlines()
        title = lines[0].replace("# ", "")
        url = lines[2].replace("Source URL: ", "")
        text = "\n".join(lines[6:])
        documents.append({"file": path.name, "title": title, "url": url, "text": text})
    return documents


def make_chunks(documents):
    """Split each document into paragraph chunks that keep the title, section, and source URL."""
    chunks = []
    for document in documents:
        section = ""
        for line in document["text"].splitlines():
            line = line.strip()
            if line == "":
                continue
            if len(line) < 40 and not line.endswith("."):
                section = line
                continue
            chunks.append({
                "id": len(chunks) + 1,
                "title": document["title"],
                "section": section,
                "url": document["url"],
                "text": line,
            })
    return chunks


def words(text):
    """Turn text into a set of lowercase words, leaving out common filler words."""
    return set(re.findall(r"[a-z0-9]+", text.lower())) - STOP_WORDS


def search(query, chunks, k=3):
    """Return the k chunks that share the most words with the query, with their scores."""
    query_words = words(query)
    scored = []
    for chunk in chunks:
        chunk_words = words(chunk["title"] + " " + chunk["section"] + " " + chunk["text"])
        score = len(query_words & chunk_words)
        if score > 0:
            scored.append((score, chunk["id"], chunk))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [(score, chunk) for score, chunk_id, chunk in scored[:k]]


if __name__ == "__main__":
    chunks = make_chunks(load_documents())
    print(len(chunks), "chunks made")
    questions = [
        "How many moons does Mars have?",
        "What is the radius of Jupiter?",
        "Mercury surface temperature",
    ]
    for question in questions:
        print()
        print("Question:", question)
        for score, chunk in search(question, chunks):
            print(score, chunk["title"], "|", chunk["section"], "|", chunk["text"][:70])