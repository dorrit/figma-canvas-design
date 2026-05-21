# figma-canvas-design

Hermes skill for designing directly in the Figma canvas through the `hermes-figma-bridge` plugin.

## Install

```bash
mkdir -p ~/.hermes/skills/creative
rsync -a ./ ~/.hermes/skills/creative/figma-canvas-design/
```

Start a fresh Hermes session or reload skills after installing.

## Requires

- Bridge/plugin repo: `hermes-figma-bridge`
- Figma plugin running with Bridge URL `http://localhost:3131`
- Bridge running with:

```bash
cd hermes-figma-bridge
HOST=localhost PORT=3131 npm run bridge
```

## Contents

- `SKILL.md` - workflow and usage guidance
- `references/commands.md` - command protocol reference
- `scripts/send.py` - helper to send commands and wait for results
