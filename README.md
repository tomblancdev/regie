<p align="center"><img src="ui/static/logo-animated.svg" alt="la régie — house as code" width="640"></p>

# La Régie

**A smart home as files.** One `home.yml` says what the house is — the
rooms, the people, the things and how each is reached — and one engine lays
the brain down from it: Home Assistant, Mosquitto and Zigbee2MQTT as pinned
containers, their whole configuration rendered, and (from 0.2) what only
their APIs can set — the onboarding, the integrations, the registries, the
Zigbee names, groups and bindings. Rendering twice changes nothing; a
rebuilt brain with the same file and the same secrets is the same house,
and the same Zigbee network — nothing re-pairs.

It is built for *every* house, along two axes that have to be there from
the first commit or never are:

- **profiles** — where a brain runs. The engine assumes a Debian-like host
  with podman and systemd, nothing more: `ct` (an LXC container, a VM, a
  mini-PC — Quadlet units, host networking) now; `pi`, `docker` later.
- **packs** — what a house does. A pack is a folder: the services it
  brings, the templates it instantiates from the things, the schema fields
  it adds, its tests, and since 0.38 the code that thinks for it. `lighting`
  now; `presence`, `energy`, `security`, `media`, `voice`, `matter`,
  `cameras` the day a need names them. **A house adds its own packs** from a
  directory of its choosing — the same loader, the same shape — so what must
  stay private never enters this repo.

### A pack that carries code (0.38 · 0.44 · 0.45)

A pack folder may name one Python module beside its `pack.yml` —
`hooks: hooks.py`, a declaration, so a stray `.py` in a folder never runs —
and the engine calls it at the four places a run has for a pack, and at a
fifth when a person asks:

| hook | called | does |
|---|---|---|
| `vocabulary(house)` | the house cross-checked, and `regie check` | returns `(words, lines)` — the words this pack adds to the house, merged **flat** so another pack may read them (`house.shapes()` is the fx pack's), and the lines `regie check` prints under the vocabulary. Two packs claiming one word is refused |
| `check(house)` | the house cross-checked, after the engine's own words | returns `(errors, warnings, hints)` — lines in the pack's own wording, the engine prefixes none |
| `context(house)` | the render's context is built | returns names for the templates, merged **flat** (`fx_scripts`, not `packs.fx.scripts`) — two packs claiming one name, or a pack claiming the engine's, is refused at render, never a silent overwrite |
| `apply(conductor)` | the conductor's run, after its own steps | `conductor.step(name, state, detail)`, with `.house`, `.ha`, `.root`, `.check` and the open websocket at `.ws` |
| `share(house, kind, id)` | `regie share`, never a run | returns `{file name: text}` for a thing of this house stripped for a friend's plain Home Assistant, or `None` when the kind is not this pack's — which is how the engine finds the one pack that owns `fx`. `id` absent means every one of that kind. A thing that cannot travel raises a `HouseError` saying why |

Each is optional; the module is imported once, **from its path** — the packs
ship as data, and a house pack lives outside the installed engine entirely,
so one loader serves both and a house pack is a plugin on exactly the
product's terms. A hook's own `HouseError` is the pack's word; anything else
raised is renamed with the pack that raised it — the family never meets a
traceback.

**The declared module is the pack's face, not the limit of its code** (0.44):
it is loaded as a package whose search path is the pack's own folder, so
`hooks.py` says `from .compiler import …` and the rest of the pack lives
beside it — inside the folder, never outside. `fx` is the worked example: its
shapes, its backends, its four-hundred-line compiler, its schema fragment and
its tests are one folder, and the engine holds none of an effect's
arithmetic. A house pack shipping its own shapes and its own compiler is a
folder, on exactly these terms.

**What a hook may own.** It PLACES what leaves with the pack's own rendered
files (the palette pack's kept palettes are the phone's own documents in the component's store, never a rendered object the manifest
remembers). It may not own something that must be UN-placed once the pack is
gone — a Lovelace resource, a config entry: a pack no longer in `packs:` is
never loaded, and code that does not run undoes nothing. Those stay the
engine's.

**A pack folder is code.** A pack that declares `hooks:` runs inside the
engine's own process, as whoever runs `regie` — root, on the brain, with the
conductor's token in reach. Loading one trusts its author exactly as much as
the engine's. There is no sandbox and a convincing-looking one would be
worse than this paragraph; what the engine does instead is name them before
they run — `regie check` marks each such pack `+hooks`, `regie packs` prints
the file.

The **schema is the contract** (`schema: 1`, [`home.schema.json`](src/regie/schema/home.schema.json)):
`kind` and `via` are open vocabularies — an unknown value is a warning,
never an error, so a new use case is a pack, not a schema bump. **A pack's
own fields are its own file** — `schema: schema.json` beside its `pack.yml`,
merged in when the house carries the pack: a house that does not enable `fx`
has no `fx:` block at all. Labels come
from a table per language ([`labels/`](src/regie/labels)); the same dashboard
prints in the family's words in any house.

## What it does

| Verb | Does | Since |
|---|---|---|
| `regie check home.yml` | validates the schema (the packs' fragments merged, the included files first so a fault names the file), cross-checks every reference, prints the plan: the radios, the broker's users, the secrets it needs, what is not paired yet — and since 0.4 the vocabulary: the modes and periods, each room's roles (filled / waiting), its scenes and the scripts they render, the effects' backend and every stretch, the stories; `hints:` beside `warnings:` | 0.1 · 0.4 |
| `regie render home.yml --out DIR` | writes the units (the profile's) and the config tree (the base's and the packs'): Home Assistant's `configuration.yaml`, packages and dashboard, Mosquitto's conf/ACL/passwd, one Zigbee2MQTT instance per radio with its devices and room groups. Marks what it writes, prunes what the house no longer names, never touches what it did not write; files that hold a secret are `0600` | 0.1 |
| **the vocabulary** (0.4) | five words, one pack each, written **by role** before a single bulb exists and filled by the walk: **signals** (`house_period` from four times edited in the UI, `daylight` from the sun, `night`, `house_occupied`, `house_quiet`, `<room>_occupied`), **modes** (`input_select.house_mode`, a transition per mode, the clock rules, the defaults that follow), **scenes** (`script.<room>_<scene>` by role, with a `label`, an `icon` and `tags:` of its own; a look may name the **places** inside a role — its `layout:` words, or a prefix several of them share — and `run:` gives a look something that MOVES while it holds; `<room>_default` = what "on" means now per period × daylight), **fx** (`script.fx_<shape>`: shapes are bricks — `flash · fade · pulse · blackout · strike · lightning · flicker · glitch · neon · fire`, any number a `[lo, hi]` drawn at run time — backends compile them at the protocol's resolution and say what they stretch), **notify** (`script.tell`, the mouth), **scenarios** (a story file → a script). `include:` brings the small files in — `rooms/*.yml`, `modes.yml`, `fx.yml`, `scenarios/*.yml`, and since 0.35 `scenes.yml`: **the house's looks, declared once** and inherited by every room that has a role they name — a room says what differs, refuses a look with `false`, places one with `true` | 0.4 · 0.35 |
| **the dashboard** (0.10) | **the descent**, generated from the rooms' files: one page per rung — the house · a room · a group of lights · a place inside it — and the last rung is Home Assistant's own light panel. *A page answers one question and offers one way on; a step with one way on is not a step*: a room whose single role holds every light it has does not draw that role, and a group of two or three bulbs is drawn where it stands instead of earning a page. One row does two things (the icon toggles, the row walks down, the bar dims). What a room's page shows is **declared**: the looks its file marked `pinned`, and nothing else — every other look waits one tap away. Its cog opens the room's own settings: the defaults, the kill-switches, and the **health** of its things (`sensor.<room>_offline`) | 0.10 |
| **the palette** (0.20) | `fx.palettes:` — ONE value for the whole house, `sensor.house_palette`: an arc of the hue circle that never crosses the yellow-green quarter, one accent from the far side, a saturation, a white, and the level, alive and life parts. A named palette gives numbers; `today` gives rules and the day draws within them — a pure function of the day, the roll (« Une autre ») and the house's name, ONE arithmetic in Python (the component's own `palette.py`, which the brain runs and the engine reads by path — `regie palette` prints the coming days as colour bars). The select « La palette », the hour it turns « Change à ». **A room says its part** (0.21): `palette: today` on any look, then `color: band · roam · accent` and `ct: white` read the sensor at recall, every brightness goes through the level curve and the bulb's scatter of the day, the day picks how many candidates roam. **Life** (0.22): a palette with `life:` puts a random shape on a random bulb now and then while a look that reads it holds — a level shape anywhere, a colour shape on a still bulb alone, never the same bulb twice in a row, behind the look's own ↻ switch; a room refuses with `life: false`. **The house** (0.23): the chip « Palette du jour » on the house card (`look: today, rooms: all`), « Repeint les pièces » (the hour, the roll or the select repaint the rooms LIT in a palette look, never turn anything on), the Atelier on the phone (four sliders, three selects, a name, « Essayer », « Ajouter » into a Perso slot) **The Atelier's hands** (0.24): palettes kept on the phone under free names — **documents in the component's store since 0.42** (`.storage/regie.palettes`, no ceiling, no helper left behind), whose names are the face of the select — **and the day's rules one document more since 0.43**: absent while the house follows the files, written the moment a hand moves a slider, freed again the moment the files carry the same word. « Nouvelle », « Au hasard », « Supprimer », « Enregistrer sous » and the rules tab are five websocket commands, the kept palettes and the rules pulled into the file by `regie pull home.yml palettes` (0.33) where the conductor frees one the file now carries; the accent is one more colour a roaming bulb dwells on. **The window** (0.25): `regie-atelier.js`, the product's own card on Réglages — a button opens a window with the palettes by name, the ring, the curve, the chips, « Au hasard » and the week the rules give | 0.20 → 0.25 |
| **the plan** (0.13) | `plan:` — the flat drawn from declarations: the house gives the frame (`size`, centimetres) and a drawing to lay under the walls; every room gives its outline, its doors and windows on it, and where each thing hangs, by role and by place. One tab, drawn with easy-floorplan (vendored, `base/www/VENDOR.md`), registered by `apply` as a Lovelace resource — never an extra module, which races the app's registry polyfill: a badge per placed thing, the bulb's own colour pooled on the plan, a room tinted by its motion sensor, holding a room opens its page. **`regie look --room <id>`** writes a look tried on the real ceiling in the house's grammar, ready to paste under `scenes:`. **The workbench** (0.14): `apply` opens « L'Atelier du plan », a storage dashboard seeded once with the card, for the card's own drag-and-drop editor; **`regie pull home.yml plan`** writes the draft back into the room files' `plan:` blocks and nothing else, **since 0.16 the draft follows the files at every converge** unless it holds edits not yet pulled — then the converge says so and keeps them (the conductor remembers what it last seeded, `.regie/plan-seed.json`, and compares the way the pull reads, never on the editor's re-minted ids); **`regie push home.yml plan`** re-seeds the draft from the files regardless | 0.13 · 0.14 · 0.16 · 0.33 |
| **what the phone owns** (0.33) | ONE rule for every thing a person may tune on the phone that the files also declare — a knob the file declares a value for (a period's hour, a room's look for a stretch of the day, the hour the palette turns), the plan's draft, the palette's store (a kept palette, and the day's rules since 0.43 — whose seed rides inside the document, since the files always declare rules): three readings (the files, the phone, the conductor's memory of what it last wrote) and one word at every converge — *follows the files* · *the file moved, the phone had not: the file leads* · *edited on the phone, kept, not yet pulled* · *both moved, by hand*. A knob the file only gives a birth word to (a switch born on, the house's first mode) is the family's after its first breath. **`regie pull home.yml [knobs\|plan\|palettes]`** brings the phone's edits into the house files leaf by leaf, every other byte kept (`edit.py`); **`regie push`** the files' word onto the phone, the hand's override | 0.33 |
| **the skin** (0.10 · a library at 0.11) | `house.theme` — a palette in the house's own words (`ground · panel · edge · ink · ink_soft · accent · lit · alert`) plus the geometry that carries as much of the feel (a card's radius, a tile's icon radius, the height of a feature bar), mapped onto the frontend's own variables with separate light and dark modes; `apply` makes it the default for both. **`use:` picks one of the themes the product carries** — `nuit` (soft dark, no borders, Manrope), `verre` (translucent over a glow) or `atelier` (painted steel) — and anything beside it overrides that theme, palettes merging key by key. The typefaces ride **inside the brain** — a theme may name a family but not load one — as one ES module of `@font-face` rules with the data inlined, so nothing is fetched at runtime | 0.10 · 0.11 |
| **Assist** (0.31) | `assist:` — the voice assistant wired to an LLM that may live on a host that SLEEPS: `llm: { url, model }` (Home Assistant's own `ollama` entry, then its conversation agent with the Assist API — the context, the history, `think`, one instruction line added to Home Assistant's prompt: full sentences in the house's language, colours by their English name in tool calls), `ceiling: { watchman: { url, target, token }, replies }` (a watchman's contract — Le Veilleur's: `GET /api/targets/<t>` answers `up`, `POST …/wake` with the bearer the named secret holds — rendered as `binary_sensor.tower_awake`, a REST read every 30 s that is *unavailable* when the watchman cannot be read, never "off", and `rest_command.knock_ceiling`), `expose: { lights: roles \| rooms \| all, scenes, also, never }`, `pipeline: { name, prefer_local }`. **Le Portier** (`conversation.porter`, the product's own component `custom_components/regie`) is the pipeline's agent: the host awake → the turn goes to the LLM's agent in the same chat log; asleep → the house's line and the knock; unknown → asked anyway, a failure said as what it is. Home Assistant has no fallback agent and a catch-all custom sentence would beat every built-in command — hence a doorman. `apply` makes the entry and the agent (a sub-entry walker; the model checked on the server first — the brain would download it otherwise), decides what Assist SEES (the rooms' lights by role, the looks under their labels, never a bulb, a walk or a mesh's permit-join switch) and keeps the pipeline « <house> » in the house's language, prefer local on, preferred | 0.31 |
| **the walker** (0.39) | A look that MOVES — `run: { drift: … }`, or a room's part of the palette — is a walk, and **a walk is a sequence of LEGS, one order per leg**: the walker (the product's own component, which ships with every house since 0.39) computes the leg the clock is in, its end and the time it has left, and says it ONCE — `moveToHue` + `transtime` in raw ZCL through Zigbee2MQTT for a Zigbee bulb (`order: move` for the move order at a whole-unit rate instead, re-anchored each leg), `light.turn_on` + `transition` for a Matter one, and the stepped loop at the floor for a bulb that can ramp neither (`check` says which). The hue stays a pure function of the clock, so nothing is stored and a restart re-anchors mid-leg with one order for the remainder; the bulb's `on` or brightness report re-arms it (a TRÅDFRI stops turning on either). The room's ↻ switch is still the only truth — `regie.walk` refuses to start without it, `regie.stop` ends a room's walks and lands each bulb where it is, and every bulb of a look off turns it off. A leg travels at most `span` degrees (170 by default): one order needs an unambiguous direction. A colour bulb is declared to the brain with every mode it can report (`xy`, `hs`, `color_temp` — Zigbee2MQTT names one and names xy), so the walk's own hue mode is read back without a word and colour reaches the mesh as hue and saturation. Measured on the bulbs, 2026-09-07: 8 640 commands an hour on one room become ≈ 250, and a Zigbee bulb writes NO state row while it walks | 0.39 |
| **Voice** (0.34, 0.37) | `assist.voice:` — the house's ears and mouth as ADDRESSES (a capability is an address, never a place): two Wyoming doors (`stt: { url }`, `tts: { url, voice }`) or ONE door serving both verbs (`{ url, voice }` — a server announcing speech to text and text to speech, such as `wyoming_openai` bridging Wyoming to a standard OpenAI-shaped speech server). `apply` makes one `wyoming` entry per door (host + port, the integration's one form), remembers each verb's entry and address (a verb whose door moved loses its entry; two doors folded into one re-make two entries into one), reads every engine's entity id from the registry (the entry's title is the server's own word — `faster-whisper` serving Parakeet, `openai` for the bridge — never guessed), the language tag the engine spells, the voice checked against the engine's list, and sets the pipeline's speech fields. `assist.mics:` places a device of the brain's registry (the phone's companion app) in the room it asks from | 0.37 |
| `regie mint home.yml` | writes every secret the house needs and does not have yet (a Zigbee network key, the broker's passwords…) — into *your* store, whatever it is | 0.1 |
| `regie init DIR` | a starter house and its secrets, in an empty directory | 0.1 |
| `regie up home.yml` | the rendered brain running on this host (the profile's runtime): units placed, images pulled when absent, a service restarted when its unit or a file it reads once changed — Home Assistant reloaded by domain instead when a package, a theme or a dashboard changed (0.28) —, the pinned custom components fetched and verified by digest; `--check` prints the plan | 0.2 |
| `regie apply home.yml` | **the conductor**: what only the API can set — the first boot (the owner, analytics off), the long-lived tokens the house names, the reverse proxy it trusts, floors and areas (with what people say for them; a room whose id changed is adopted by its old id, now an alias), the knobs the files seed once (the periods' times, the first mode — the UI's value kept after), the backup schedule, **one config entry per thing that names an `integration:`** (the broker rides the same walker; a box that is several things to Home Assistant lists them — `integration: [heos, denonavr]`) and the application credentials the OAuth ones take (secrets `<domain>_client_id` + `<domain>_client_secret`). Declarative, idempotent, keyed on names that survive a rebuild; `--check` prints the plan. A flow that needs a person — a PIN on a screen, a consent in a browser, read from the brain itself — is never started by a converge: the line says `by hand: regie link <thing>`; a thing that does not answer is `waiting`, tried again next time. Since 0.7 it also makes the **mesh** match the rows: every thing wears its id, every room with Zigbee lights has its group holding exactly its lights, every `bind:` is a binding inside the mesh (a binding the house does not name is removed only when its target is ours; a thing paired with no row is reported, never removed). Since 0.8 it introduces the **Thread border router** to Home Assistant (the `otbr` entry, pointed at the box's own REST API) — but **only while the router is already holding the house's network**: the flow mints a network of its own on a router holding none, so a reset box `waits` rather than becoming a Thread network nobody can reproduce | 0.2 · things 0.3 · the mesh 0.7 · Thread 0.8 |
| `regie link home.yml <thing>` | one thing's integration with a person at hand: the PIN typed from its screen, the consent's address printed for a browser and the brain's callback awaited — then the entry, the same walker. A consent comes back through `my.home-assistant.io` (Home Assistant's default) unless the house says `house.my: false` — then the brain's own door is the callback (`<url>/auth/external/callback`, the address a vendor's app registers) and `default_config` is rendered without `my` | 0.3 |
| `regie doctor home.yml` | **the brain's health after a converge** (0.30), one line per check, read and never written: every unit active and running the image its unit names (since when), the brain's own version against the pin (the profile's tested one — a house's own is said), `up` with nothing left to do, the configuration valid as the brain reads it, every entity the packages and the dashboards name present in the brain, no repair open, no ghost (an entity the registry keeps and nothing provides any more), the mesh's join window closed; beside the verdict, what is nobody's fault — the things that do not answer, the log since the start, the recorder (its file, the open run, whether the last one closed clean or was killed). A red line is a disagreement between the brain and the files: exit 1. The collection's `brain` role runs it after `apply` and, strict, fails the play on a red | 0.30 |
| `regie backup` / `restore` | Home Assistant's own backup through its API | 0.8 |
| `regie share home.yml <kind> [<id>]` | **one thing travels alone** (0.45): a thing of this house as a **blueprint** a friend imports into a plain Home Assistant — no La Régie, no component, no HACS, and no helper, because the app's Import door (the only one a person who never opens a file can use) cannot make one. `share home.yml fx strike` writes `script/regie/fx_strike.yaml` under `--out` (default `blueprints/` beside `home.yml`) and prints the URL to paste, appended to `share.url:`; no id sends every one of that kind. An **effect** travels whole with ZERO inputs — the rendered script under a six-line `blueprint:` head, its own `target` and `restore` filled at each call — and it names no house. What to send and how to strip it is the pack's (`share`, the fifth hook); the verb and the refusals are the engine's. The product's own 33 shapes are rendered into [`blueprints/`](blueprints) at every tag, and a tag whose shapes render something else is refused | 0.45 |
| `regie pair home.yml --room <area> [--role <role> --at <place>]` | **the walk's Zigbee half**: the room is the session — the join window opens on the radio, a person holds the thing's reset button, and the thing introduces itself. Its kind is read from its own interview (the `exposes` list), its vendor and model come with it, the name is generated, and the **row is printed, never written**; a control that can send commands is proposed bound to its room, a light blinks and ends dark. The window is closed again whatever happens. `--adopt <address>` takes a thing already in the mesh (an interrupted walk), `--time` shortens the window, `--coordinator` picks the radio | 0.7 |
| `regie pair home.yml --matter --room <area> [--code <code>]` | **the walk's Matter half**: the thing commissioned by the phone (a fresh one — Bluetooth, the phone puts it on the Wi-Fi) or by a code the server commissions over IP, then adopted into a proposed row keyed on its serial; `apply` rooms and names the device from the row | 0.5 |
| `regie suggest` | the mesh's opinion on rooms, from link quality — suggests, never assigns | 0.8 |

Secrets are **values** the engine is handed (`--secrets FILE`, or
`REGIE_SECRET_<NAME>`); it never knows the store. sops, age, a password
manager, a `.env` — the house's business.

## Try it on the witness house

```sh
pip install git+https://github.com/tomblancdev/regie@v0.2.0
regie check  examples/maison-temoin/home.yml --secrets examples/maison-temoin/secrets.example.yml
regie render examples/maison-temoin/home.yml --secrets examples/maison-temoin/secrets.example.yml --out /tmp/brain
```

or with nothing installed:

```sh
podman run --rm -v "$PWD:/house" ghcr.io/tomblancdev/regie check /house/home.yml
```

[`examples/maison-temoin`](examples/maison-temoin) is five rooms on two
floors, one thing of every kind, two people, the product's packs and one of
the house's own, four room files, a modes file, a story — rendered and
validated on every commit (and `check_config`'d in the pinned Home
Assistant before a release). It is the
documentation and the smoke test at once. Its addresses are the RFC
documentation reserves: it describes nowhere.

## How it is meant to work, in a house

1. `regie init` (or copy the witness), edit `home.yml`: the rooms, the
   people, the radio's address, the door (`oidc:` if you have a provider —
   without it, Home Assistant's own login), the owner account, the packs.
   Then the small files it `include:`s — the house's looks once
   (`scenes.yml`: Jour, Doux, Soirée, Nuit **by role**, inherited by every
   room that has the role), one file per room (`rooms/<room>.yml`: its
   label, what people say, its **roles**, what differs from the house's
   looks and the looks of its own, what "on" means per period and
   daylight), `modes.yml`, `fx.yml`, one story per file — written before
   any bulb exists.
2. `regie mint` → put the secrets in your store.
3. `regie render --out /srv/home` on the host, `regie up` → an empty brain
   with its units, its broker, its Zigbee instance. `regie apply` → its
   people, its integrations, its dashboards.
4. `regie pair --room living --role main` → walk the room; the rows appear
   with their role; everything written by role lights up at once.
5. Every later change is a line in `home.yml`, a `render`, an `up`, an
   `apply`. Automations are packages, read-only in the UI by Home
   Assistant's own rule; `automations.yaml` is rendered empty every time —
   a draft saved there from the UI lives until the next render.

A **fleet** runs the same verbs from a converge through the ansible
collection [`tomblancdev.regie`](ansible) — role `engine` installs the CLI
from this tag, role `brain` hands the house over and runs the verbs. Both paths go
through the same code, so the fleet never has a feature the house lacks.

## Layout

| Part | What | Where |
|---|---|---|
| the engine | `check` · `render` · `up` · `apply` · `link` · `mint` · `init` — the include merger, the fx compiler — and the verbs declared for 0.5 | [`src/regie/`](src/regie) |
| the schema | the contract every house writes to | [`src/regie/schema/`](src/regie/schema) |
| the base | the config tree every profile renders, the dashboard's descent (`dash.py`) and the skin (`theme.py`, `base/fonts/`) | [`src/regie/base/`](src/regie/base) |
| themes | the skins the product carries — `nuit` · `verre` · `atelier` | [`src/regie/themes/`](src/regie/themes) |
| profiles | `ct` — Quadlet units, host networking | [`src/regie/profiles/`](src/regie/profiles) |
| packs | `lighting` — room groups (+ per role, per layout row), the rooms that sense (0.17: one automation per room on its occupancy, the look of the hour when `<room>_dark` says so, off only what the sensors lit, a switch and a pin per room), silent alerts, the room's health sensor · the vocabulary: `signals` (+ `<room>_dark` and the occupancy's hold, 0.17) · `modes` · `scenes` (+ the room's look memory, 0.17) · `fx` (shapes/ the bricks, backends/ the envelopes) · `notify` · `scenarios` · `when` (0.18: a thing's state, or the house's mode, picks a look, a mode or a story — one automation per thing, a switch each; the verbs in `verbs.py`, rendered once) · `hands` (0.19: the remotes — a gesture profile per model in `hands.py`, a behaviour from the shelf per remote, one automation per remote) · **the packs that carry code** (0.38): `fx` (`hooks.py` — the shapes' words, the backend and the shapes checked, `fx_scripts` compiled; and since 0.44 `compiler.py` + `schema.json` beside them: the whole use case in one folder), `palette` (`hooks.py` — the kept palettes settled at every converge) | [`src/regie/packs/`](src/regie/packs) |
| labels | the family's words, per language | [`src/regie/labels/`](src/regie/labels) |
| the witness | `maison-temoin` | [`examples/`](examples) |
| the luggage | the product's own blueprints — 33 effects, one file each, for a plain Home Assistant; rendered by `regie share` at every tag, never written by hand | [`blueprints/`](blueprints) |
| the collection | `tomblancdev.regie` — the fleet driver | [`ansible/`](ansible) |
| the image | `ghcr.io/tomblancdev/regie` | [`Containerfile`](Containerfile) |

## This repo carries no environment

Anyone can run this. Whoever does keeps their addresses, hostnames,
domains, room names and house word in their own configuration; the only
thing crossing between that and this repo is a pinned tag. CI runs
[`tools/no-environment.sh`](tools/no-environment.sh) first: examples and
tests describe nowhere (RFC 5737 / 3849 / 7042 / 2606 reserves). A house's
own packs are the seam for the rest.

## Development

```sh
pip install -e ".[dev]"
ruff check . && ruff format --check . && pytest -q
```

### A test, and a photograph

**A test says what the product must do TODAY. A photograph says what it USED TO
do** — the other side of its `assert` is a replica of code the product has
deleted, kept in the suite only until the rewrite it guards is trusted, and the
day it goes the house loses no behaviour. That one sentence is the whole
criterion, and the suite holds itself to it
([`tests/test_photographs.py`](tests/test_photographs.py)):

* a replica of dead code lives in a module named `frozen_<version>.py`, which
  defines no test of its own and is never imported by `src/`;
* every test that reads one carries `@pytest.mark.photograph`, and every marked
  test reads one — the mark is never decoration, and a photograph is never
  silent;
* a marked test says in its docstring what it guards, which is what tells a
  reader when it may go;
* a frozen module carries only what a photograph still compares — an oracle
  nobody holds anything against is not a proof, it is a copy.

```sh
pytest -m photograph          # everything the suite still holds to a dead design
pytest -m "not photograph"    # the product as it stands
```

Two kinds of test are NOT photographs, and the mark is what keeps them apart.
**Old data read by current code** — a manifest of the shape 0.31 wrote, a reload
memory from 0.28 — is behaviour the product must still have: delete those tests
and a real house with an old tree breaks. And **a version in a docstring** —
`0.17:`, `0.28:` — says when the behaviour arrived, not that it is gone.

One photograph is too big for the suite and lives beside the house that runs it:
the palette's value was written down on the brain for eleven rolls before the
0.42 landing and read back after (`scripts/palette-proof/` in the lab's own
repo). Same idea, same rule — it goes when the rewrite is trusted.

The profile pins the versions this release was tested against
(Home Assistant 2026.12.3, Mosquitto 2.0.22, Zigbee2MQTT 2.13.0); a house may
override them under `pins:` and `doctor` says so. A bump of the product
is a tag; a schema change ships a `migrate` and a line in the
[changelog](CHANGELOG.md).

**A release is one command** (0.29). Write the changelog entry with the
work — `## <version> — <title> (<date>)`, the file's first entry — and
commit it; then:

```sh
sh tools/release.sh 0.29.0
```

bumps the three version marks together (`pyproject.toml`, the collection's
`galaxy.yml`, the engine role's pin), runs CI's checks on the tree that will
be tagged, commits, cuts the annotated tag with the entry's title and pushes.
It refuses a dirty tree, marks that disagree, a version that is not above
the current one or a tag that exists, an entry that is not this version, a
branch behind its upstream; red checks leave nothing committed. The checks
run through `RELEASE_RUN` when set (a laptop with nothing on it but podman:
`RELEASE_RUN="podman run --rm -v $PWD:/src -w /src docker.io/library/python:3.13-slim"`);
git stays on the host. Whoever pins the tag does so in their own
configuration.

**Trying an engine change on a fleet's brain, with no tag:** the `engine`
role's `regie_source` — a checkout on the controller — installs the engine
from the working copy, its version labelled `+local.<digest>`; the next run
without it puts the tag back ([`ansible/roles/engine`](ansible/roles/engine)).

MIT — Tom Blanc.
