# TDD template

Sections, in order. Drop one only if it truly doesn't apply, and say so in a line rather than leaving it out silently.

1. **Summary**: what is being built or changed and the headline design decision, in three or four sentences.
2. **Context and problem**: the current state, what is wrong or missing, and who is affected. Link the Jira ticket and any spike.
3. **Goals and non-goals**: goals as testable outcomes, and non-goals as things a reader might assume are included.
4. **Proposed design**: the main section. Cover components and responsibilities, data model and schema changes, APIs and contracts, key flows (a sequence list or diagram), and the workspaces and services touched. Explain why the design works, not just what it is.
5. **Alternatives considered**: each rejected option and the reason, so the choice can be re-judged later.
6. **Risks and open questions**: what could go wrong, how it is mitigated, and what is undecided with an owner for each.
7. **Security, privacy, and compliance**: data handled, access control, and anything touching PHI or regulated data. Say "none" explicitly if so.
8. **Testing plan**: unit, integration, and end-to-end coverage, and how the riskiest parts will be verified.
9. **Rollout and migration**: phases, feature flags, backfills, rollback plan, and monitoring or alerts.
10. **Work breakdown**: ordered tasks or tickets with rough sizes.

Keep it as short as the design allows. Aim for a document a reviewer can approve or push back on in one sitting.
