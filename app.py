import csv
import unicodedata
from functools import lru_cache
from pathlib import Path

from deep_translator import GoogleTranslator, MyMemoryTranslator
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

BASE = Path(__file__).parent
PAGE_SIZE = 40


def plain(word):
    word = word.replace("œ", "oe").replace("æ", "ae")
    return unicodedata.normalize("NFD", word).encode("ascii", "ignore").decode()


with open(BASE / "words.csv", encoding="utf-8-sig", newline="") as file:
    WORDS = sorted((row["word"] for row in csv.DictReader(file)), key=plain)

app = FastAPI()
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")


@app.get("/")
def home():
    return FileResponse(BASE / "static" / "index.html")


@app.get("/api/words")
def words(letter: str = "a", page: int = 1):
    matches = [w for w in WORDS if plain(w).startswith(letter.lower())]
    pages = max(1, -(-len(matches) // PAGE_SIZE))
    page = min(max(page, 1), pages)
    start = (page - 1) * PAGE_SIZE
    return {"words": matches[start:start + PAGE_SIZE], "page": page, "pages": pages}


@lru_cache(maxsize=None)
def lookup(word):
    try:
        return GoogleTranslator(source="fr", target="en").translate(word)
    except Exception as error:
        print(f"Google failed: {error}")
        return MyMemoryTranslator(source="fr-FR", target="en-GB").translate(word)


@app.get("/api/translate")
def translate(word: str):
    if word not in WORDS:
        raise HTTPException(404, "Word not in the book")
    try:
        return {"word": word, "meaning": lookup(word)}
    except Exception as error:
        print(f"Translation error: {error!r}")
        raise HTTPException(502, f"Translation failed: {error}")
