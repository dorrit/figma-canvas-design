# Figma Canvas Bridge - Command Reference

All commands are sent as JSON to `POST /command` on the bridge. Each returns
`{ ok: true, command: { id, type, payload, createdAt } }`. The plugin executes
asynchronously; read the result at `GET /results/<id>` or watch the
`commandExecuted` WebSocket event.

## Inspection

### inspectSelection

```json
{ "type": "inspectSelection", "payload": { "maxDepth": 4 } }
```

Returns:

```json
{
  "selection": [
    {
      "id": "1:23",
      "name": "Promo MLBB",
      "type": "FRAME",
      "x": 0, "y": 0, "width": 1080, "height": 1350,
      "fill": "#101820",
      "autoLayout": { "layoutMode": "VERTICAL", "itemSpacing": 28, "paddingTop": 96, ... },
      "children": [ ... ]
    }
  ]
}
```

### inspectNode

```json
{ "type": "inspectNode", "payload": { "nodeId": "1:23", "maxDepth": 3 } }
```

### getColorVariables

```json
{ "type": "getColorVariables", "payload": {} }
```

Returns:

```json
{
  "variables": [
    {
      "id": "VariableID:1:9",
      "key": "...",
      "name": "Brand/Primary",
      "collectionId": "...",
      "resolvedType": "COLOR",
      "valuesByMode": { "1:0": { "r": 1, "g": 0.8, "b": 0.2, "a": 1 } }
    }
  ]
}
```

## Creation

### createFromSpec

The main dynamic generator. Spec is recursive — frames hold children.

Supported `type` values: `FRAME`, `TEXT`, `RECTANGLE`, `ELLIPSE`, `IMAGE`.

Common fields on any node:

| field            | description                                         |
|------------------|-----------------------------------------------------|
| name             | layer name in Figma                                 |
| x, y             | position (ignored inside auto-layout parents)       |
| width, height    | size                                                |
| fill / fills     | hex string, paint object, or array of paint objects |
| strokes          | array of paints                                     |
| strokeWeight     | number                                              |
| effects          | array of Figma effect objects                       |
| cornerRadius     | number                                              |
| opacity          | 0..1                                                |
| rotation         | degrees                                             |
| variableBindings | `[{ field, variableId }]`                           |

Frame-only fields:

| field      | description                                           |
|------------|-------------------------------------------------------|
| autoLayout | `{ layoutMode, primaryAxisSizingMode, ... padding }`  |
| children   | array of node specs                                   |

Text-only fields:

| field                 | description                          |
|-----------------------|--------------------------------------|
| text / characters     | the actual string                    |
| fontName              | `{ family, style }`                  |
| fontSize              | number                               |
| bold                  | shortcut for `fontName.style="Bold"` |
| lineHeight            | `{ unit:"PERCENT"\|"PIXELS", value }`|
| letterSpacing         | `{ unit, value }`                    |
| textAlignHorizontal   | LEFT, CENTER, RIGHT, JUSTIFIED       |
| textAlignVertical     | TOP, CENTER, BOTTOM                  |
| textCase              | UPPER, LOWER, TITLE, ORIGINAL        |

Image-only fields:

| field      | description                                    |
|------------|------------------------------------------------|
| imageBytes | base64-encoded image bytes (PNG/JPG)           |
| imageHash  | reuse existing image hash from another node    |
| scaleMode  | FILL, FIT, CROP, TILE                          |

Paint object (fills/strokes) variants:

```json
{ "type": "SOLID", "color": "#ff0000" }
```

```json
{
  "type": "GRADIENT_LINEAR",
  "gradientTransform": [[1,0,0],[0,1,0]],
  "stops": [
    { "position": 0, "color": "#1a1a2e" },
    { "position": 1, "color": "#e94560", "opacity": 0.8 }
  ]
}
```

Effect example (drop shadow):

```json
{
  "type": "DROP_SHADOW",
  "color": { "r": 0, "g": 0, "b": 0, "a": 0.4 },
  "offset": { "x": 0, "y": 16 },
  "radius": 32,
  "spread": 0,
  "visible": true,
  "blendMode": "NORMAL"
}
```

### createPromoFrame

Quick preset for topup-style promos.

```json
{
  "type": "createPromoFrame",
  "payload": {
    "name": "MLBB Promo",
    "width": 1080,
    "height": 1350,
    "background": "#101820",
    "accent": "#ffcc33",
    "badge": "FLASH DEAL",
    "title": "PROMO MLBB",
    "subtitle": "Diamond cepat masuk.",
    "cta": "ORDER SEKARANG"
  }
}
```

### createFrame

Empty styled frame.

```json
{
  "type": "createFrame",
  "payload": { "name": "Story", "width": 1080, "height": 1920, "background": "#000000", "x": 1200, "y": 0 }
}
```

## Modification

### cloneAndModify

Clone a source frame, then patch its children by name or id.

```json
{
  "type": "cloneAndModify",
  "payload": {
    "sourceNodeId": "1:23",
    "name": "Promo Free Fire",
    "x": 1300,
    "changes": [
      { "target": { "byName": "Title" },    "patch": { "text": "PROMO FREE FIRE" } },
      { "target": { "byName": "Badge" },    "patch": { "text": "FF FLASH",    "fill": "#ff5252" } },
      { "target": { "byName": "CTA" },      "patch": { "text": "ORDER FF" } }
    ]
  }
}
```

`target` accepts either `{ byName: "Title" }` (deep search) or `{ nodeId: "1:42" }`.

`patch` accepts any of:

| field            | applies to       |
|------------------|------------------|
| name, x, y       | any node         |
| width, height    | resizable nodes  |
| fill / fills     | shapes, text     |
| stroke / strokes | shapes, frames   |
| strokeWeight     | shapes           |
| effects          | any              |
| cornerRadius     | shapes, frames   |
| text / characters| TEXT             |
| fontName         | TEXT             |
| fontSize         | TEXT             |
| lineHeight       | TEXT             |
| letterSpacing    | TEXT             |
| textAlign*       | TEXT             |
| variableBindings | nodes that bind  |

### patchNode

Apply a patch to a single node directly.

```json
{
  "type": "patchNode",
  "payload": {
    "nodeId": "1:24",
    "patch": { "text": "Diamond Murah", "fontSize": 72, "fill": "#ffd84d" }
  }
}
```

### moveNode / resizeNode / setText / deleteNode

Atomic ops, useful for fine adjustments.

```json
{ "type": "moveNode",   "payload": { "nodeId": "1:24", "x": 200, "y": 400 } }
{ "type": "resizeNode", "payload": { "nodeId": "1:24", "width": 800, "height": 600 } }
{ "type": "setText",    "payload": { "nodeId": "1:25", "characters": "Halo" } }
{ "type": "deleteNode", "payload": { "nodeId": "1:30" } }
```

## Export

```json
{
  "type": "exportNodes",
  "payload": {
    "nodeIds": ["1:23", "1:99"],
    "settings": { "format": "PNG", "constraint": { "type": "SCALE", "value": 2 } }
  }
}
```

Supported formats: `PNG`, `JPG`, `SVG`, `PDF`. Constraint types: `SCALE`, `WIDTH`, `HEIGHT`.

Result:

```json
{
  "exports": [
    { "nodeId": "1:23", "name": "Promo MLBB", "format": "PNG", "base64": "iVBORw0KGgo..." }
  ]
}
```

To save:

```bash
curl -s http://localhost:3131/results/<command-id> | jq -r '.result.output.exports[0].base64' | base64 -d > out.png
```

## Events (WebSocket)

Connect to `ws://localhost:3131/ws?role=subscriber`.

Server messages:

```json
{ "kind": "hello", "clientId": "...", "role": "subscriber" }
```

```json
{ "kind": "event", "event": { "type": "selectionChanged", "selection": [...], "page": "Home" } }
```

```json
{ "kind": "event", "event": { "type": "pageChanged", "page": "Brand Kit", "pageId": "..." } }
```

```json
{ "kind": "event", "event": { "type": "documentChanged", "counts": { "create": 1, "update": 0, "delete": 0, "propertyChange": 2 } } }
```

```json
{ "kind": "event", "event": { "type": "commandExecuted", "commandId": "...", "ok": true } }
```

```json
{ "kind": "event", "event": { "type": "commandResult", "commandId": "...", "ok": true, "output": { ... } } }
```

Client may send:

```json
{ "kind": "ping" }
```

The bridge replies `{ "kind": "pong", "at": <ts> }`.

## HTTP endpoints summary

| method | path             | purpose                                    |
|--------|------------------|--------------------------------------------|
| GET    | /health          | status, queue, inFlight leases, results, ws clients |
| POST   | /command         | enqueue a command                          |
| GET    | /commands/next   | (plugin only) lease next command, not destructive pop |
| POST   | /results         | (plugin only) submit result and clear inFlight lease |
| GET    | /results/:id     | read result by command id                  |
| POST   | /events          | publish an event (testing or external)     |
| GET    | /events          | list recent events                         |

## Auth

If `FIGMA_BRIDGE_SECRET` is set on the bridge, every HTTP request must include
`x-figma-bridge-secret: <secret>`, and WS upgrade must include `?secret=<secret>`
in the query string. Plugin UI has a Secret field that adds the header
automatically when present.
