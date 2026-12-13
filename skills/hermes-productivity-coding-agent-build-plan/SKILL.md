---
name: coding-agent-build-plan
description: Use when Vinny asks for a plan his coding agent builds.
---

# Build Plans For The Coding Agent

Use when Vinny asks "how would you build this" and says not to build, and the plan is handed to the coding agent who builds the skills. The plan is the deliverable: thorough enough that the builder needs no follow-up question.

## Procedure

1. Read the source spec file he names. Keep its own names exactly (script names, defect codes, column names, offer terms). Add a field or rule only when one of the spec's own rules needs it to run, and state which rule needs it.
2. Load the skill for every system the build touches (the cloud machine, the data source, the site, the mailer) before writing.
3. Ground the plan in live reads taken in the same turn: machine state, installed packages, a live count from the data source he named. Label every number as measured or not verified. When something could not be checked, say so in one sentence and move on.
4. Run the arithmetic (pool sizes, funnel rates, worst-case run times) with a tool, never in your head. Show the rates that are assumed as assumptions.
5. Write the plan in this order:
   - Short answer: the build steps in the order they would run.
   - What was measured for the plan.
   - Where each piece runs (this machine against the cloud box).
   - File tree, then each config file with its fields.
   - One section per pipeline step: input, output columns, rules.
   - Driver commands.
   - Test fixtures and numbered acceptance tests.
   - Data sources, with an expansion order when the first pool runs short.
   - The operator steps that go into the built skill.
   - Values only Vinny sets.
   - What is not in the first build.
   - The source spec's prohibitions, carried into the build.
6. When he asks for a website, give it its own section and take the style from the page he names as the style guide: read that live page's computed styles (fonts, sizes, colours, corner radii) and its section order, then map each section to the new offer one by one.

## Review the draft before it is sent

- One value, one field. Anything that appears in more than one place (a price, a heading, a sender address) is read at build time from one config entry. Where the source spec disagrees with itself, list the value under "values only Vinny sets" and use the one he picks once he picks it.
- Search the plan for every other form of a value he has settled (for example the other price inside a heading). None may remain outside text that quotes the source spec.
- Every feature that receives data names its concrete storage and read path before anything is built on it: the endpoint or file, where the record lands, how the agent reads it back, and one test submission that proves the chain. State whether the evidence is the local source file or the running service.
- Every credentials file the new code reads gets exact parsing rules: encoding, byte order mark, line endings, whitespace, comment lines, an export prefix, surrounding quotes, an empty or missing value. The key is never printed, logged or written to an output file.
- ASCII text only, no em dashes. Check the character counts with a tool.

## Deliver

Send it through the email-sender skill as a text report attached to a short email. Each later revision bumps the subject (v2, v3) and its body lists what changed.
