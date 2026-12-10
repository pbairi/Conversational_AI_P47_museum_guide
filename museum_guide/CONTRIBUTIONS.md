# Contribution matrix - Group 47 

| Member | Reg. No. | Technical responsibility | Source files / functions | Tests | Commit IDs | Video timestamp | Technical challenge resolved |
|---|---|---|---|---|---|---|---|
| PRAVEEN KUMAR BAIRI | 2025AA05846 | Data + L6 semantic retrieval | `data/exhibits.json`, `embedder.py`, `retriever.py` (`search`, `search_vector`, `related`, `find_by_title`) | T1, N4, N6, probe script | ac5812364dd3a729a47935028a299bb54ca739cf,c1fd6f72eb3956edeee5961117504164f116de9c,ba49ab225f1c5a391cbbe194d026493d4eb1a68b | 00:12–07:50 | inconsistent handling of singular and plural words, such as telescope and telescopes. This affected retrieval accuracy in our offline backend.|
| SANDEEP PALVADI | 2025AA05909 | L5 memory layer (SQLite) | `memory.py` (`add_interest`, `get_state`, `set_state`, `forget_visitor`) | T2, T6, memory unit test | c73741d1881945bb768555da6db8a66ec9815f00,59fff29cedff6367c5a8040530eec48dffddedb5,93dbfd6b6e717e4da018f8c8987b9167be861f49,60e0e9e5156e4e5930a1cd9b60630bafb77dfee6 | 08:30–13:20 | ensuring that an explicit preference overrides an inferred preference without losing previously accumulated weight.|
| P ANUSHA | 2025AA05712 | L1-L3 NLU + dialogue manager | `nlu.py`, `orchestrator.py` (`handle`, `_target`, `_blend`, `_do_recommend`, `_do_interest`) | T3, T4, T5, N5, N7 | [hash] | [13:50–15:35] | handling references without sufficient prior context |
| Member 4 | [Reg] | Responses, validation, CLI, test + evidence tooling | `responder.py`, `cli.py`, `tests/`, `scripts/` | N1, N2, N3, R1, R2, validator test, `probe_dialogue_edges.py` | [hash] | [mm:ss-mm:ss] | e.g. output validator blocking ungrounded citations |

> The split above is a *suggested* division of the code. Each member must change it to match who actually writes/commits what,
> and must be able to explain and run their own part in the video. Commit IDs and timestamps must be real.
