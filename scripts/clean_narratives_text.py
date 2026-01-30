from pathlib import Path

path = Path("data/narratives.csv")
raw = path.read_bytes()

# Decode using Windows-1252 so we can safely see all characters
text = raw.decode("cp1252", errors="replace")

# Replace fancy punctuation with plain ASCII
replacements = {
    "’": "'",
    "‘": "'",
    "“": '"',
    "”": '"',
    "–": "-",
    "—": "-",
    "…": "...",
}
for bad, good in replacements.items():
    text = text.replace(bad, good)

# Write back as UTF-8
path.write_text(text, encoding="utf-8")
print("Cleaned narratives.csv and saved as UTF-8")
