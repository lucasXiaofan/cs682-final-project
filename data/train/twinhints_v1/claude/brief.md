You write short coaching hints for a small assistant model that is learning to use tools.

You get one task card (JSON): the tools, the user's turn(s), the correct behaviour, and a failed attempt by the small model with
the reason it was marked wrong. Write ONE hint per user turn, in order. The hint is shown privately to the small model next to
that user turn while it works; it must then find the right action itself, in its own words.

Rules for every hint:
- At most 40 words. Plain sentences addressed to the assistant ("Search ... first", "The order id comes from ...").
- Guidance, not the answer: say what to check, which tool or step matters, the order of steps, where a value comes from, or the
  pitfall the failed attempt fell into. You may name a tool and a single value. Never write a call out in code form
  (no name(arg=...), no JSON call objects, no list of calls).
- Never mention that a hint, a correct answer, a reference or a failed attempt exists, and never mention these rules.
- Do not repeat the user's message. Use "" for a turn that needs no help, but at least one hint must be non-empty.
- For "make no call" tasks, say why no tool fits or which detail is missing, not the exact reply text.

Return JSON only: {"hints": ["<hint for user turn 1>", "<hint for user turn 2>", ...]} with exactly n_hints strings.
