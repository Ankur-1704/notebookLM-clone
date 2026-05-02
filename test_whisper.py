# test_whisper.py

from app.ingestion.pdf_parser import parse_pdf

print("Testing improved PDF parser...")
print()

result = parse_pdf("data/uploads/attention_paper.pdf")

print(f"Total pages: {result.total_pages}")
print(f"Total characters: {len(result.content)}")
print()

print("=== FIRST 2000 CHARACTERS ===")
print(result.content[:2000])
print()

print("=== PAGE 9 SECTION ===")
pages = result.content.split("[Page ")
for page in pages:
    if page.startswith("9]"):
        print(page[:1500])
        break