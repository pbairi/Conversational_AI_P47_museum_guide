# Contribution matrix - Group [ID]  (fill in BEFORE recording the video and submitting)

| Member | Reg. No. | Technical responsibility | Source files / functions | Tests | Commit IDs | Video timestamp | Technical challenge resolved |
|---|---|---|---|---|---|---|---|
| PRAVEEN KUMAR BAIRI | 2025AA05846 | Data + L6 semantic retrieval | `data/exhibits.json`, `embedder.py`, `retriever.py` (`search`, `search_vector`, `related`, `find_by_title`) | T1, N4, N6, probe script | [hash] | [mm:ss-mm:ss] | e.g. plural/lexical mismatch ("dinosaurs") in LSA fallback -> added light stemmer |
| SANDEEP PALVADI | 2025AA05909 | L5 memory layer (SQLite) | `memory.py` (`add_interest`, `get_state`, `set_state`, `forget_visitor`) | T2, T6, memory unit test | [hash] | [mm:ss-mm:ss] | e.g. explicit vs inferred interest priority |
| Member 3 | [Reg] | L1-L3 NLU + dialogue manager | `nlu.py`, `orchestrator.py` (`handle`, `_target`, `_blend`, `_do_recommend`, `_do_interest`) | T3, T4, T5, N5, N7 | [hash] | [mm:ss-mm:ss] | e.g. resolving "it"/"the second one" from stored state |
| Member 4 | [Reg] | Responses, validation, CLI, test + evidence tooling | `responder.py`, `cli.py`, `tests/`, `scripts/` | N1, N2, N3, R1, R2, validator test, `probe_dialogue_edges.py` | [hash] | [mm:ss-mm:ss] | e.g. output validator blocking ungrounded citations |

> The split above is a *suggested* division of the code. Each member must change it to match who actually writes/commits what,
> and must be able to explain and run their own part in the video. Commit IDs and timestamps must be real.
