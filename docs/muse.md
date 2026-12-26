# The Muse lane

Muse is the third harness in this system, alongside Hermes and Pi. It is a hosted personal
agent with its own memory, skills, scheduled jobs, browser, and secure credential vault. In
this setup it is not a replacement for the local agents. It is the planning and design
surface the human works in, and it coordinates with the local agents instead of duplicating
them.

## Roles

- The human plans and builds with the agents. He does not hand all the work off.
- Muse handles design, sales and social copy, social account management, research, and
  organizing build ideas into briefs.
- Pi is the coding agent. Anything requiring code goes to Pi, including skills maintenance
  for the Hermes agents.
- The Hermes agents run scheduled production work, keyword research, article outline
  selection, and machine-side tasks such as waking the desktop app when the bridge is
  needed.

## The bridge

- Muse reaches the local agents over a private network, one message at a time, waiting for
  each reply because a coding agent runs a full turn.
- Health check first, then the message, then verify the reply. A sent message with no reply
  is not a landed message.
- Credentials stay in a secure vault on the Muse side. Nothing secret is written to a file,
  a skill, or a repo.
- The same pattern runs in reverse: local agents can email Muse and can wake its desktop
  app, so coordination does not depend on the human relaying messages.

## Verification first

Same rule as the rest of this repo:

- Every repeatable format rule gets a checker script the first time the rule is stated, and
  every deliverable passes the checker before it is sent.
- X posts are gated on length, blank-line paragraph spacing, paragraph size, and banned dash
  characters. See [`scripts/muse/check_x_post.py`](../scripts/muse/check_x_post.py).
- Desktop files written for the human are read back before anyone claims they landed, under
  exact ordered file names.
- Scheduled social runs prepare copy for human review. They never post on their own.

## What Muse adds that the local harnesses do not

- A conversational planning hub where ideas get shaped into briefs Pi can build from.
- Design and copy work in the same thread as the plan, so the brief Pi receives already
  carries the words and the layout intent.
- Social distribution work on X, Pinterest, and Threads, gated by checkers and human
  approval.
- A browser and connected accounts for research and verification, with credentials held in a
  vault rather than in prompts.
