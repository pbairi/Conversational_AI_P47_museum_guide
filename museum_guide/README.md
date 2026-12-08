# Meridian Museum Exhibit Conversational Guide (Project P47) - Assignment 1, Phase I

**Course:** Conversational AI (S1-26_AIMLCZG521) | **Project number:** P47 = ((5846+5909+5712+5329) mod 50) + 1 = (22796 mod 50) + 1 = 46 + 1 = **47**

## 1. Purpose
A stateful, text-based museum guide for a *fictional, synthetic* museum (30 exhibits in 5 galleries). Visitors ask about exhibits
by topic, say what they like, get recommendations and find where things are. The guide cites the exhibit record behind every fact.

**Selected L4-L8 capabilities (Phase I):**
* **L5 - Memory:** SQLite-backed visitor profile (explicit + inferred interests, visited exhibits), session dialogue state
  (focus exhibit, last result list, pending clarifying question) and turn log. Persists across sessions.
* **L6 - Semantic retrieval:** exhibit text embedded and indexed with FAISS; cosine similarity with a relevance threshold.

**L1-L3:** rule-based intent routing / goal-action loop (`orchestrator.py`), controlled templated outputs with citation
validation (`responder.py`), input validation and layered architecture.

## 2. Architecture (see `docs/` and the report)
`User input -> nlu.clean_input / parse -> orchestrator (reads state) -> action: exact lookup | FAISS retrieval | memory op ->
responder templates -> validate_reply -> memory (writes state) -> output`

| File | Responsibility |
|---|---|
| `src/museum_guide/nlu.py` | input cleaning/validation, intent + topic extraction |
| `src/museum_guide/embedder.py`, `retriever.py` | embeddings (SBERT or offline LSA), FAISS index, search, title lookup |
| `src/museum_guide/memory.py` | SQLite memory (profile, session state, turn log) |
| `src/museum_guide/orchestrator.py` | dialogue manager / goal-action loop, error recovery |
| `src/museum_guide/responder.py` | response templates, citations, output validation |
| `src/museum_guide/cli.py`, `chat.py` | CLI |
| `tests/`, `scripts/` | pytest suite, scenario runner, limitation probe |

## 3. Prerequisites and setup (Linux, macOS and Windows)
* **Python 3.10 or newer** (developed on 3.13), 64-bit. On Windows install it from python.org and tick **"Add python.exe to PATH"**;
  on Debian/Ubuntu: `sudo apt install python3 python3-venv python3-pip`.
* No API keys, no secrets. Network is needed only to `pip install` and for the one-off ~90 MB sentence-transformers model
  download (optional - without it the app uses its built-in offline LSA embeddings automatically).
* Disk: the full install (sentence-transformers + PyTorch) is roughly 1-2 GB; the **lite** install is a few hundred MB.

Open a terminal **inside the project folder** (the one that contains `chat.py` and `requirements.txt`).

| | Linux / macOS (bash) | Windows (PowerShell) |
|---|---|---|
| **Set up once** | `bash setup.sh` (or `bash setup.sh --lite`) | `powershell -ExecutionPolicy Bypass -File setup.ps1` (or add `-Lite`) |
| **Chat** | `.venv/bin/python chat.py --visitor alice --trace` | `.venv\Scripts\python.exe chat.py --visitor alice --trace` |
| **Tests + evidence** | `bash scripts/run_all.sh` | `powershell -ExecutionPolicy Bypass -File scripts\run_all.ps1` |
| **Tests only** | `.venv/bin/python -m pytest` | `.venv\Scripts\python.exe -m pytest` |

The setup scripts create `.venv`, install `requirements.txt` and, if that fails (for example PyTorch cannot be installed), fall back to
`requirements-lite.txt`. Using `.venv\Scripts\python.exe` directly means you never have to *activate* the environment, which avoids the
PowerShell error "running scripts is disabled on this system".

<details><summary>Manual setup instead of the scripts</summary>

```bash
# Linux / macOS
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt          # or requirements-lite.txt
```
```powershell
# Windows PowerShell
python -m venv .venv
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned     # once, only if activation is blocked
.venv\Scripts\Activate.ps1
pip install -r requirements.txt          # or requirements-lite.txt
```
```bat
:: Windows Command Prompt
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
```
</details>

`cp .env.example .env` (Windows: `copy .env.example .env`) is optional; it lets you override the settings listed in the file.
`EMBEDDER=auto` uses sentence-transformers if installed/downloadable, otherwise the built-in LSA embeddings
(the active back-end is printed at start-up and recorded in every trace).

## 4. Run
With the environment activated you can simply type `python chat.py ...`; otherwise use the interpreter paths from the table above.
```
python chat.py --visitor alice --trace      # interactive; --trace shows intent, retrieval scores, memory reads/writes
python chat.py --visitor alice --embedder lsa
```
Example session:
```
You: Tell me about dinosaurs and fossils      -> Ridgeback Titan [E20] + 2 related exhibits
You: Where is it?                              -> "Ridgeback Titan" is in Natural History, Ground Floor, Room N1. [E20]
You: I love astronomy and the ocean            -> stores interests, recommends exhibits
You: What should I see next?                   -> personalised list, skips exhibits already seen
You: Forget my interests                       -> erases the stored profile
```
Type `exit` to quit. Memory is keyed by `--visitor` and stored in `data/memory.sqlite`: re-launch with the same id to see the
profile persist ("Welcome back"). Delete that file to reset every visitor.

## 5. Tests and evidence
```
bash scripts/run_all.sh                                                     # Linux / macOS / Git Bash
powershell -ExecutionPolicy Bypass -File scripts\run_all.ps1                # Windows
```
Both run pytest (18 tests), the six scenario transcripts and the two probes, and write everything to `./evidence`.
* `tests/test_phase1.py` - T1-T6 functional (cover 6 use cases, L5 and L6), N1-N7 negative/edge, plus component unit tests; `tests/test_regressions.py` - bugs found by the dialogue probe.
* `evidence/test_log.jsonl` - the real input/output of every tested turn; `evidence/transcripts/S1-S6.md` - scenario runs.

**Evidence back-end note:** the files in `./evidence` shipped with this repository were generated on Linux with the offline `lsa` back-end
(the SBERT model could not be downloaded in the environment where they were produced). On your machine, run the evidence script again;
if you use `sbert` and a test fails because cosine scores differ, tune `MIN_SCORE_SBERT` in `.env`, then regenerate the evidence and update the report.

### Troubleshooting
| Symptom | Fix |
|---|---|
| PowerShell: "running scripts is disabled on this system" | Use the `powershell -ExecutionPolicy Bypass -File ...` commands and `.venv\Scripts\python.exe`, or run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once. |
| `python` is not recognised (Windows) | Re-run the Python installer and tick "Add python.exe to PATH", or use `py` instead of `python`. |
| `python: command not found` (Linux/macOS) | Use `python3`; the scripts pick it automatically. |
| `ensurepip is not available` / venv fails (Debian/Ubuntu) | `sudo apt install python3-venv python3-pip`, then rerun `setup.sh`. |
| `pip install` of sentence-transformers / torch fails or is slow | Use the lite install (`setup.sh --lite` / `setup.ps1 -Lite`); the app works fully with the offline embeddings. |
| `ModuleNotFoundError: faiss` | The environment is not installed or not active: rerun setup, or call `.venv` interpreter explicitly. A 32-bit Python or a very new Python version without a `faiss-cpu` wheel can also cause this - use 64-bit Python 3.10-3.13. |
| `ModuleNotFoundError: museum_guide` | Run from the project root and start the app with `chat.py` (it adds `src/` to the path), or set `PYTHONPATH=src`. |
| Strange characters in the console (Windows) | `chcp 65001`, or use Windows Terminal; the app already switches its output to UTF-8. |
| "Welcome back" never appears | You used a different `--visitor` name or deleted `data/memory.sqlite`. |

## 6. Limitations
* Rule-based intent detection: unusual phrasings can be mis-routed; one intent per message.
* LSA fallback is weaker than SBERT on paraphrases (see `evidence/limitations_probe.md`).
* Synthetic 30-exhibit dataset; English only; single user per terminal; no authentication.
* No LLM generation: responses are templates over retrieved records (by design for grounding).

## 7. Team ownership
See `CONTRIBUTIONS.md`. Phase II (plan only, not implemented): see report section 3.

Data: all exhibits are invented (fictional museum); no personal data or credentials are stored.
