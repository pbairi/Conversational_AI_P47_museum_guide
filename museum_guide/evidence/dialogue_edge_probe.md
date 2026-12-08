# Dialogue edge-case probe (real outputs, unedited)

## D1: `I don't like dinosaurs`
*Expected behaviour:* should NOT store 'dinosaurs' as a liked topic

*Intent/action:* `search` / `search`

```
Best match for "I don't like dinosaurs":
Ridgeback Titan - Natural History, Ground Floor, Room N1 (c. 150 million years ago)
  A nine-metre fossil skeleton of a plant-eating dinosaur with a spiny ridge along its back. A digital layer shows how muscles and skin may have covered the bones. [E20]
Also relevant:
  2. Devonian Seas Fossil Slab (Natural History, Ground Floor, Room N1) [E24]
  3. Aurora: Blue Whale Skeleton (Natural History, Ground Floor, Atrium) [E19]
You can ask "where is it?", "tell me more", or refer to "the second one".
```
*Memory after turn:* `[('fossil', 0.25, 'inferred'), ('dinosaur', 0.25, 'inferred')]`

## D2: `I love astronomy but I hate ships`
*Expected behaviour:* should store astronomy only

*Intent/action:* `interest` / `interest`

```
Noted - I'll remember that you like astronomy.
Based on what you just told me, you might enjoy:
  1. Brass Orrery of the Solar System (Science and Space, Floor 2, Room S2) - because: you like astronomy [E09]
  2. Astrolabe and Sextant Cabinet (Maritime and Trade Heritage, Lower Level, Room T2) - because: you like astronomy [E27]
  3. Refracting Telescope of 1680 (Science and Space, Floor 2, Room S3) - because: you like astronomy [E11]
You can ask "where is it?", "tell me more", or refer to "the second one".
```
*Memory after turn:* `[('astronomy', 1.0, 'explicit')]`

## D3: `tell me about the dinosuar`
*Expected behaviour:* should tolerate a typo and find the dinosaur exhibit

*Intent/action:* `search` / `search`

```
I couldn't find an exhibit that matches that. I can help with: Ancient Worlds; Maritime and Trade Heritage; Modern and Contemporary Art; Natural History; Science and Space. Try rephrasing, or ask about a topic like "fossils", "stars" or "ships".
```
*Memory after turn:* `[]`

## D4: `Tell me about whales and where is it`
*Expected behaviour:* should answer both parts (two intents)

*Intent/action:* `location` / `location`

```
Which exhibit do you mean? Name one (e.g. "the Brass Orrery") or ask about a topic first.
```
*Memory after turn:* `[]`

## D5: `Où est le squelette de la baleine ?`
*Expected behaviour:* unsupported language: should say so politely

*Intent/action:* `search` / `search`

```
I couldn't find an exhibit that matches that. I can help with: Ancient Worlds; Maritime and Trade Heritage; Modern and Contemporary Art; Natural History; Science and Space. Try rephrasing, or ask about a topic like "fossils", "stars" or "ships".
```
*Memory after turn:* `[]`

## D6: `tell me about the second one`
*Expected behaviour:* no prior list: should ask what is meant

*Intent/action:* `detail` / `detail`

```
Which exhibit do you mean? Name one (e.g. "the Brass Orrery") or ask about a topic first.
```
*Memory after turn:* `[]`

## D7: `What's the weather like in the dinosaur gallery?`
*Expected behaviour:* in-scope noun + out-of-scope ask

*Intent/action:* `out_of_scope` / `static_reply`

```
Sorry, I can only help with the museum's exhibits: finding them, where they are, and suggesting what to see. I can't help with tickets, bookings, or topics outside the museum. Try asking about a topic like "ancient Egypt" or "stars".
```
*Memory after turn:* `[('fossil', 0.25, 'inferred'), ('dinosaur', 0.25, 'inferred')]`

## D8: `I like astronomy`
*Expected behaviour:* repeat interest should reinforce, not duplicate

*Intent/action:* `interest` / `interest`

```
Noted - I'll remember that you like astronomy.
Based on what you just told me, you might enjoy:
  1. Brass Orrery of the Solar System (Science and Space, Floor 2, Room S2) - because: you like astronomy [E09]
  2. Astrolabe and Sextant Cabinet (Maritime and Trade Heritage, Lower Level, Room T2) - because: you like astronomy [E27]
  3. Refracting Telescope of 1680 (Science and Space, Floor 2, Room S3) - because: you like astronomy [E11]
You can ask "where is it?", "tell me more", or refer to "the second one".
```
*Memory after turn:* `[('astronomy', 2.0, 'explicit')]`
