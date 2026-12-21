#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 -I -S -c 'import sys; sys.exit(sys.version_info < (3,8))'
case "${1:-}" in
  cc)
    claude plugin marketplace add "$PWD"
    claude plugin install agentsentry@agentsentry-marketplace
    ;;
  avl)
    dest="${HOME}/.local/share/agentsentry"
    mkdir -p "$dest/hooks" "$HOME/.local/bin"
    install -m 644 plugins/agentsentry/hooks/guard.py "$dest/hooks/guard.py"
    install -m 644 plugins/agentsentry/avl.py "$dest/avl.py"
    launcher="$HOME/.local/bin/agentsentry-avl"
    printf '%s\n' '#!/bin/sh' 'exec python3 -I -S -B "$HOME/.local/share/agentsentry/avl.py" "$@"' > "$launcher"
    chmod 755 "$launcher"
    echo "Installed $launcher"
    ;;
  *) echo 'Usage: ./install.sh cc|avl' >&2; exit 2 ;;
esac
