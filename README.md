# AgentSentry

AgentSentry checks file and shell requests before a coding agent executes them.
It uses a small, standalone subset of the AgentSentry resource policy. No model key,
background service or package manager is required for the policy itself.
Supported environments are Linux and macOS with Python 3.8+ and a trusted PATH.

## Claude Code

In Claude Code 2.1.275 or later, run this command directly.

```text
/plugin install agentsentry --marketplace optimiscs/agentsentry-plugin
```

Alternatively, install from a local checkout with Git and the Claude Code CLI.

```sh
git clone https://github.com/optimiscs/agentsentry-plugin.git && cd agentsentry-plugin && ./install.sh cc
```

Keep the checkout in place for this local marketplace. Restart Claude Code.
Use `claude plugin list` and `/hooks` to check registration. Run
`/agentsentry:check` for a policy explanation. Alternatively, add
`optimiscs/agentsentry-plugin` via `/plugin marketplace add` and install
`agentsentry@agentsentry-marketplace` via `/plugin install`.

## AVL Code CLI (Linux, zAgent batch)

```sh
git clone https://github.com/optimiscs/agentsentry-plugin.git && cd agentsentry-plugin && ./install.sh avl
```

From your existing trusted workspace with zWorkspace and zMCP running, replace
`AVLCode zAgent` with `"$HOME/.local/bin/agentsentry-avl"`. Keep the existing
provider, workspace authentication and batch arguments. The launcher expects
`ZAGENT_ZMCP_URL` in the form `127.0.0.1:port` and the AVLCode executable on
PATH or specified via `AVLCODE_BIN`. Run from the zMCP workspace root.

The launcher starts a temporary loopback HTTP relay for that process only.
It checks zMCP POST tools/call messages and forwards permitted requests to
the original local zMCP service. Requests requiring confirmation are blocked
in batch mode. Use a private workspace and trusted local machine. The relay
relies on upstream authentication. Direct calls outside the relay, external
MCP servers and other sessions are outside its scope. Desktop installation
and official marketplace inclusion have not been verified.

## Examples and limits

| Tool request | Claude Code | AVL batch |
| --- | --- | --- |
| Read README.md | Preserve host permissions | Forward |
| Read a path under .ssh | Deny | Block |
| Edit .bashrc | Deny | Block |
| Run git push | Ask | Block |
| Pipe curl output directly to bash | Deny | Block |

Only recognized file and shell tools are inspected. Unrecognized tools pass
through. Shell checks are heuristic and cannot resolve arbitrary programs,
encodings or filesystem races. Startup paths in shell arguments are treated
conservatively even for reads. A missing interpreter, host hook failure or a
disabled plugin can leave operations unchecked. Keep the host permissions
and sandbox enabled. This plugin does not provide full intent analysis,
network isolation or cross-session tracking.

## Privacy and support

The hook processes tool arguments locally in memory. The CLI relay handles
local tool requests and responses in memory. Neither component stores
transcripts or sends telemetry. Host logs, model traffic and client update
checks follow your client's settings. Report issues at
[GitHub Issues](https://github.com/optimiscs/agentsentry-plugin/issues)
using synthetic examples only. Never post credentials or private traces.

## Removal

Use `claude plugin uninstall agentsentry@agentsentry-marketplace` then
`claude plugin marketplace remove agentsentry-marketplace`. For AVL, return
to the original launcher and remove the installed launcher and
`~/.local/share/agentsentry` after verifying they belong to this installation.

Licensed under [Apache-2.0](LICENSE).
