---
description: Explain the installed AgentSentry policy and how to verify its hook safely.
disable-model-invocation: true
---
Explain that the plugin checks file and shell requests before execution.
Describe the three outcomes using these hypothetical examples only.
- Reading README.md leaves the host permission check unchanged.
- Writing a shell startup file is denied.
- A git push requests review.
Do not access files, invoke tools, request credentials or claim the hook is active.
Tell the user to verify the PreToolUse registration in their client's hooks panel.
