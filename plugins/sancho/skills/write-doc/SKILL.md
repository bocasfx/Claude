---
name: write-doc
description: Drafts a Spike document or a Technical Design Document (TDD) for Rodolfo from a topic, Jira ticket, or notes, then creates it as a Google Doc once he approves the draft. Use when asked to write, draft, or start a spike doc, spike write-up, TDD, tech design, or design doc.
argument-hint: "[spike|tdd] [topic, Jira key, or notes]"
---

# Write doc

Produces two kinds of document. Pick the kind from the request, and ask if it is unclear.

| Kind | Purpose | Template |
|---|---|---|
| **Spike** | Answers one question within a timebox and ends in a recommendation | [spike-template.md](spike-template.md) |
| **TDD** | Proposes a design for a change and gets it agreed before building | [tdd-template.md](tdd-template.md) |

## Process

1. **Gather input.** Read what Rodolfo gave you: the topic, Jira ticket (read it with the Atlassian tools if a key is given), linked docs, and notes. Read the relevant code when the doc depends on it. Never invent facts: if the template needs something you don't know (a deadline, an owner, a measurement), leave a visible `TODO:` and list the TODOs at the end of your reply.
2. **Ask only what blocks the draft.** One short batch of questions at most, and only for things you can't find yourself (the spike's question, the TDD's goals). Otherwise draft first.
3. **Draft in the conversation** as Markdown, following the template's section order. Rodolfo reviews and edits it here.
4. **Create the Google Doc only after he approves the draft.** Creating it is outward-facing, so confirm first. Load `anthropic-skills:google-workspace` before the first Drive or Docs call and follow it. Title the doc `Spike: <topic>` or `TDD: <topic>`, and put the Jira key at the end of the doc as a bare key. Report the doc link. If the Google connector isn't authorized, say so and hand over the Markdown instead; don't ask for tokens or codes.
5. **Revisions** go to the same doc (edit it, don't create a copy) once it exists.

## Writing rules

- Lead with the conclusion: a reader who stops after the summary should know the recommendation (spike) or the proposed design (TDD).
- Be concrete: name modules, workspaces, APIs, and numbers. Cut filler and hedging.
- State uncertainty where it exists, and separate what was measured or verified from what is assumed.
- Prefer a short table or list over prose for options, tradeoffs, and risks. Keep the whole doc as short as the content allows.
- Write for engineers on the team who lack your context. Define acronyms and link to sources.
- No AI attribution anywhere in the doc.
