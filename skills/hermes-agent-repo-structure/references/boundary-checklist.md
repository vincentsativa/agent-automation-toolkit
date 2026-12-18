# Boundary checklist

Use when deciding whether a piece stays in the main repo, becomes a package inside it, or gets its own repo.

| Signal | Action | Why |
| --- | --- | --- |
| Pieces share state or change together | Keep in one repo, separate packages | Splitting moves the coupling, it does not remove it |
| Reusable logic, no outside consumer | Package inside the main repo | Consumers get the interface without repo sprawl |
| An outside consumer needs it alone | Separate repo | It has its own lifecycle and dependencies |
| Independent security boundary, such as secrets, sending mail, or production access | Separate repo or package with its own permissions | Blast radius has to be controllable |
| Only works with another piece's private state | Module, not a repo | It cannot be used alone, so a repo only hides the dependency |
| Only starts a service or orchestrates work | Keep as orchestrator; expose the contract separately | A launcher is not the reusable piece |
| Docs only, no code or tests | Section in the main repo | Docs follow the system; a separate docs repo duplicates maintenance |
| Docs with their own code, tests, or outside users | Separate repo | It then has an independent lifecycle |

## Check before splitting

1. Who consumes this piece?
2. What is its input and its output?
3. What does it need from the rest that it must not inherit?
4. Does it change on a different cadence or with different dependencies?
5. Could an outside user run it alone, with a README and one example?

If the answers force a separate boundary, split. If they only describe a convenient folder, package it.