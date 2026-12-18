---
name: agent-repo-structure
description: Use when deciding repo splits and reusable pieces.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [agent-repos, automation, composability]
    related_skills: [writing-style, vinny-constitution]
---

# Agent repo structure

Use this when the question is about boundaries: one repo or many, what belongs where, and whether a piece can be used by another piece without the whole system.

## When to Use

Use when he asks whether to split or merge repos, what piece of a system he can take, how to make a component usable by another piece, or how to explain the system so others can use it. Do not use it for ordinary debugging or for a request to build a specific script; those are their own tasks.

## Procedure

1. Name the decision he is actually asking about. Whether to split, what to take, or how to explain it. Answer that first. Do not present a build plan for a question that asks whether something is worth doing.
2. Map the system by three things: who consumes the piece, how often it changes, and what it must not leak. Folders and file types are not boundaries.
3. Default to one repo with separable packages. Keep it there when the pieces share state, change together, or have no outside consumer.
4. Split to a separate repo only when an outside consumer needs the piece alone, or it has an independent lifecycle, dependency set, or security boundary. A separate repo is a coupling decision, not a tidiness decision.
5. Give every piece a stable interface before it gets a repo: input, output, errors, and one line saying who the piece is for. A piece without an interface is a script, not a building block.
6. Separate the contract from the adapter. An orchestrator or launcher that knows how to start a service is not the reusable piece; the contract it implements is. Let consumers take the contract, the adapter, or both.
7. Treat a piece that only works with another piece's private state as a module, not a repo. If it cannot be used alone, splitting it only moves the coupling.
8. Put docs in the same repo by default. Use one map on the main README and one section per use case. Split docs into their own repo only when they carry their own code, tests, or outside users.
9. If the question is about discoverability, answer from evidence, not count. A few strong repos tied to a central site beat many thin ones. Repo count is not a trust signal and not an SEO strategy.
10. If cost is part of the question, separate cloud model cost from local compute cost. A script replaces model calls only when the work is checkable. A local model saves compute and time, not tokens. Include the break-even, not just the savings.

## Pitfalls

- Do not split by file, function, or pipeline stage. Split by consumer, change cadence, and trust boundary.
- Do not make a launcher the reusable piece. If the only thing a repo does is start a service, it is an orchestrator, and the consumer needs the underlying contract.
- Do not describe the whole system when the user asks about one piece. Answer the piece, then offer the map only if he asks for it.
- Do not treat many repos as evidence of rigor. Thin repos cost maintenance and read as filler.
- Do not claim a split is better because it is cleaner. Claim it only when a real consumer or lifecycle justifies the extra coupling.

## References

- `references/boundary-checklist.md`: the decision table for keep together, package, or split, with examples.