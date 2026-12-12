# From SillyTavern to Google Antigravity

I recently moved from SillyTavern to Google Antigravity, and I am much more satisfied with the experience.

## Why I moved

SillyTavern is a great application, and I have made many great memories with it over the past year. However, using it for genuinely long and serious roleplays became prohibitively expensive.

Gemini Carbon and Neon are currently among the strongest models for roleplaying. Before Carbon increased in price, I was already spending approximately 20 cents per response. After the price increase, serious, long-form roleplaying became unsustainable.

I was initially discouraged and assumed that long roleplays were no longer practical for me.

## Recreating my roleplay system

Google Antigravity is a Claude Code-like development environment. My experience with Claude Code helped me understand how workspaces can contain custom rules, files, and code.

I applied the same idea to Gemini and asked: **Could I recreate a SillyTavern-style preset inside Antigravity?**

After several days of experimentation, I got it working. I built a roleplay system and engine based on my modified version of the Sola preset from SillyTavern. It performs well: Gemini follows the trackers and rules, updates its notebook when events occur, and adheres closely to the writing rules.

I have seen little practical difference between responses produced in Antigravity and those from SillyTavern. Antigravity lacks SillyTavern's polished interface and regex features, but its background tracking is consistently reliable.

## Cost

Antigravity is also substantially more cost-effective.

I use the Ultra plan, which costs $100 per month. After a roleplay session with more than 100 turns, my weekly usage had decreased by only about 5%. That same session could have cost approximately $20 or more with Carbon in SillyTavern.

Under this setup, I could potentially complete roughly:

- 2,000 turns per week
- 8,000 turns per month

This is for $100 per month, making the cost significantly more manageable.

## Scene and memory management

Antigravity performs especially well when preserving context over long roleplays.

I set up the following process:

1. When a scene ends, I write `((Record this scene))`.
2. Gemini creates a short summary of the scene in its own folder as a scene card.
3. Gemini saves the full transcript separately and links it to the scene card.
4. The scene cards are indexed for later retrieval.

When a character refers to an earlier event, Gemini searches for and reads the relevant scene card. If the summary is too vague, it opens the full transcript and verifies the exact details automatically.

As a result, it can recall events from hundreds of messages earlier without needing the entire scene loaded in the current conversation.

## Lore accuracy

My current roleplay is set in *Game of Thrones*, a setting with extensive lore and history. I provided Antigravity with:

- The full five novels in text format
- *Fire & Blood*
- *The World of Ice & Fire*

Gemini can now search these sources whenever relevant lore is needed. For example, if a character enters Dorne, it can reference details about Dorne's religions, cultures, speaking styles, and minor houses.

This has substantially reduced hallucination. Gemini searches the available sources and applies the relevant information to the response. If a character asks for the exact height of Harrenhal's walls, it can retrieve a precise answer instead of guessing.

## Regenerating responses

One feature I miss from SillyTavern is the ability to edit a response directly.

I worked around this with the following command:

```text
((REDO: insert what to change and reason here))
```

Gemini then revises the response accordingly.

## Overall

Antigravity has been a major improvement for me: it is more affordable and performs better in several areas, especially for serious, long-form roleplaying.

For casual or adult roleplay sessions, I still prefer SillyTavern. I would also continue using both tools: Antigravity for serious, long-form roleplays and SillyTavern for other use cases.
