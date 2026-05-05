#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLUGIN_DIR="${SCRIPT_DIR}"
GENERATED_MARKETPLACE_ROOT="${HOME}/.claude/local-marketplaces/bio-svg-tools"
SKILL_DEST="${HOME}/.claude/skills/bio-svg"
BIN_DEST_DIR="${HOME}/.local/bin"
BIN_RENDER_DEST="${BIN_DEST_DIR}/bio-svg-render"
BIN_AUTO_DEST="${BIN_DEST_DIR}/bio-svg-auto"
MARKETPLACE_NAME="bio-svg-tools"
PLUGIN_NAME="bio-svg"

need_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Missing required command: $1" >&2
    exit 1
  fi
}

need_python() {
  if command -v python3 >/dev/null 2>&1; then
    echo "python3"
    return
  fi
  if command -v python >/dev/null 2>&1; then
    echo "python"
    return
  fi
  echo "Missing required command: python3 or python" >&2
  exit 1
}

need_cmd claude
PYTHON_BIN="$(need_python)"

mkdir -p "${HOME}/.claude/skills" "${BIN_DEST_DIR}" "${GENERATED_MARKETPLACE_ROOT}/.claude-plugin" "${GENERATED_MARKETPLACE_ROOT}/plugins"
rm -rf "${SKILL_DEST}"
mkdir -p "${SKILL_DEST}"

cp "${PLUGIN_DIR}/standalone-skill/SKILL.md" "${SKILL_DEST}/SKILL.md"
cp -R "${PLUGIN_DIR}/references" "${SKILL_DEST}/references"
cp -R "${PLUGIN_DIR}/assets" "${SKILL_DEST}/assets"
cp -R "${PLUGIN_DIR}/scripts" "${SKILL_DEST}/scripts"

cat > "${BIN_RENDER_DEST}" <<EOF
#!/usr/bin/env bash
set -euo pipefail
if command -v python3 >/dev/null 2>&1; then
  exec python3 "${SKILL_DEST}/scripts/render_workflow_svg.py" "\$@"
elif command -v python >/dev/null 2>&1; then
  exec python "${SKILL_DEST}/scripts/render_workflow_svg.py" "\$@"
else
  echo "bio-svg-render requires python3 or python in PATH." >&2
  exit 1
fi
EOF
chmod +x "${BIN_RENDER_DEST}"

cat > "${BIN_AUTO_DEST}" <<EOF
#!/usr/bin/env bash
set -euo pipefail
if command -v python3 >/dev/null 2>&1; then
  exec python3 "${SKILL_DEST}/scripts/auto_repo_to_svg.py" "\$@"
elif command -v python >/dev/null 2>&1; then
  exec python "${SKILL_DEST}/scripts/auto_repo_to_svg.py" "\$@"
else
  echo "bio-svg-auto requires python3 or python in PATH." >&2
  exit 1
fi
EOF
chmod +x "${BIN_AUTO_DEST}"

if ! echo ":${PATH}:" | grep -q ":${BIN_DEST_DIR}:"; then
  echo "Warning: ${BIN_DEST_DIR} is not currently in PATH." >&2
  echo "Add this line to your shell profile if needed:" >&2
  echo "  export PATH=\"${BIN_DEST_DIR}:\$PATH\"" >&2
fi

rm -rf "${GENERATED_MARKETPLACE_ROOT}/plugins/${PLUGIN_NAME}"
cp -R "${PLUGIN_DIR}" "${GENERATED_MARKETPLACE_ROOT}/plugins/${PLUGIN_NAME}"

cat > "${GENERATED_MARKETPLACE_ROOT}/.claude-plugin/marketplace.json" <<EOF
{
  "name": "${MARKETPLACE_NAME}",
  "owner": {
    "name": "OpenAI Codex"
  },
  "metadata": {
    "description": "Local marketplace for the bio-svg Claude Code plugin.",
    "version": "1.0.0"
  },
  "plugins": [
    {
      "name": "${PLUGIN_NAME}",
      "source": "./plugins/${PLUGIN_NAME}",
      "description": "Generate polished SVG workflow diagrams for bioinformatics repositories.",
      "version": "1.0.0",
      "author": {
        "name": "OpenAI Codex"
      }
    }
  ]
}
EOF

claude plugin validate "${GENERATED_MARKETPLACE_ROOT}"

if claude plugin marketplace list --json 2>/dev/null | grep -Eq "\"name\"[[:space:]]*:[[:space:]]*\"${MARKETPLACE_NAME}\""; then
  claude plugin marketplace update "${MARKETPLACE_NAME}" || true
else
  claude plugin marketplace add "${GENERATED_MARKETPLACE_ROOT}" --scope user
fi

if claude plugin list --json 2>/dev/null | grep -Eq "\"name\"[[:space:]]*:[[:space:]]*\"${PLUGIN_NAME}\""; then
  claude plugin enable "${PLUGIN_NAME}@${MARKETPLACE_NAME}" --scope user || true
else
  claude plugin install "${PLUGIN_NAME}@${MARKETPLACE_NAME}" --scope user
fi

echo
echo "bio-svg update complete."
echo "Skill: ${SKILL_DEST}"
echo "CLI: ${BIN_AUTO_DEST}"
echo "Use: /bio-svg"
echo "Verify: bio-svg-auto --help"
echo "If Claude Code is already open, run: /reload-plugins"
