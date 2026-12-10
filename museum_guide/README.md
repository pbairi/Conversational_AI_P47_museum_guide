# Museum Guide – Conversational AI (P47)

## Overview
A stateful, text-based conversational museum guide for a fictional museum with 30 exhibits across 5 galleries. Users can explore exhibits, ask questions, receive recommendations, and find exhibit locations.

## Features
- Natural-language query handling
- Semantic exhibit retrieval using FAISS
- Visitor interest tracking using SQLite
- Personalized exhibit recommendations
- Context-aware dialogue
- Citation-based responses

## Requirements
- Python 3.10+
- FAISS
- SQLite
- pytest (for testing)
- sentence-transformers (optional; LSA fallback supported)

## Usage

Run from the project root directory:

```bash
python chat.py --visitor alice
```

Enable trace mode for debugging:

```bash
python chat.py --visitor alice --trace
```

Use offline LSA embeddings:

```bash
python chat.py --visitor alice --embedder lsa
```

Type `exit` to quit the conversation.

## Memory
Visitor profiles and session data are stored in:

```text
data/memory.sqlite
```

Memory persists across sessions using the visitor ID. Use the same ID to continue a previous session.

## Testing

Run the test suite:

```bash
python -m pytest
```
