---
tags:
  - "concept"
topics:
  - "[[llm-augmented-knowledge-management]]"
status: seed
created: 2026-05-21
updated: 2026-05-21
sources:
  - "[[wanderloots-llm-wiki-obsidian]]"
source_count: 1
aliases:
  - "Agentic Firewall"
  - "Obsidian Safe"
---

# Agentic Firewall

A wrapper around [[obsidian]]'s CLI that whitelists which vaults an AI agent is allowed to write to. [[wanderloots-llm-wiki-obsidian]] describes implementing it as a paired script and skill: the agent's Obsidian calls are routed through the wrapper, which only forwards to the real CLI when the requested vault is on an approved list. Calls targeting non-approved vaults are refused with an explicit message.
