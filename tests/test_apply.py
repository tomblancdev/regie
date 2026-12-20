"""The conductor against a fake Home Assistant: the few REST and websocket
calls it makes, answered from an in-memory state that behaves like the
real thing on the points that matter (onboarding refuses twice, registries
key on aliases, a flow walks its form, a discovered flow is continued, a
consent is an external step, a PIN is a form, the backup config compares)."""

import json
import re
from contextlib import contextmanager

import pytest

from regie.apply import apply, link, pair_matter, summary
from regie.apply import probe as real_probe  # bound before the fixture below stubs it
from regie.errors import HouseError
from regie.flows import walk
from regie.ha import HomeAssistant
from regie.house import load_house

FLOWS = "/api/config/config_entries/flow"
SUBFLOWS = "/api/config/config_entries/subentries/flow"
HA_PROMPT = "You are a voice assistant for Home Assistant.\nAnswer in plain text."
OAUTH = ("home_connect", "smartthings")
IOT_CLASS = {
    "home_connect": "cloud_push",
    "smartthings": "cloud_push",
    "ipp": "local_polling",
    "mqtt": "local_push",
}


class FakeWs:
    def __init__(self, ha):
        self.ha = ha
        self.subs: dict[int, str] = {}

    def call(self, type_, **payload):
        return self.ha.ws_call(type_, payload)

    def subscribe(self, event_type):
        self.ha.n += 1
        self.subs[self.ha.n] = event_type
        return self.ha.n

    def events(self, subscription, timeout):
        # what the brain fired since: the person acted while the walker printed
        while self.ha.queue:
            yield self.ha.queue.pop(0)


class FakeHA(HomeAssistant):
    def __init__(self):
        super().__init__("http://127.0.0.1:8123")
        self.onboarded = {
            "user": False,
            "core_config": False,
            "analytics": False,
            "integration": False,
        }
        self.users: dict[str, str] = {}
        # the frontend's themes: what the brain has READ (a restart reads themes/)
        # and the default it hands anyone who has never chosen one
        self.themes: dict[str, dict] = {"temoin": {}}
        self.resources: list[dict] = []  # the lovelace resources (storage mode)
        self.dashboards: list[dict] = []  # the storage dashboards, and their configs
        self.dashboard_configs: dict[str, dict] = {}
        self.default_theme = "default"
        self.default_dark_theme = None
        self.codes: dict[str, str] = {}
        self.tokens: dict[str, str] = {}  # access token -> kind
        self.llat: list[dict] = []
        self.floors: list[dict] = []
        self.areas: list[dict] = []
        self.entries: dict[str, list] = {}
        self.flows: dict[str, dict] = {}
        self.progress: list[dict] = []  # discovered flows (not started by a user)
        self.credentials: list[dict] = []
        self.consents: set[str] = set()
        self.queue: list[dict] = []
        self.off: set[str] = set()  # hosts that do not answer
        self.pin = "1234"
        self.pin_shown = 0
        self.backup_cfg = {
            "agents": {},
            "automatic_backups_configured": False,
            "create_backup": {"agent_ids": [], "password": None},
            "retention": {"copies": None, "days": None},
            "schedule": {"recurrence": "never", "time": None, "days": []},
        }
        self.n = 0
        self.devices: list[dict] = []  # the device registry
        self.entities: list[dict] = []  # the entity registry
        self.matter_down = False  # the Matter server does not answer on the loopback
        self.otbr_down = False  # the border router's REST API does not answer HA
        self.commissionable: dict[str, dict] = {}  # a pairing code -> the node it makes
        self.commissioned: list[str] = []
        self.states: dict[str, str] = {}  # the helpers' states (the knobs): unknown until set
        self.attributes: dict[str, dict] = {}  # a state's attributes, when a test gives some
        self.changed: dict[str, str] = {}  # a state's last_changed, when a test gives one
        # the logbook (0.36): the lines « Garder » wrote — entity_id, when, name, message
        self.logbook: list[dict] = []
        # the palette's store (0.42): the component's documents, by id
        self.palettes: dict[str, dict] = {}
        # the day's rules (0.43): the document a hand moved, the files' word the
        # component read at its last start, and the seed stamped at the birth of
        # the document — the three the `list` door hands the conductor
        self.palette_rules: dict | None = None
        self.palette_rules_seed: dict | None = None
        self.palette_file_rules: dict | None = None
        self.version = "2026.12.3"  # what /api/config says
        self.config_result = "valid"  # what check_config says
        self.issues: list[dict] = []  # the repairs the brain opened
        self.syslog: list[dict] = []  # system_log/list
        self.services: dict[str, list[str]] = {
            "light": ["turn_on", "turn_off", "toggle"],
            "script": ["turn_on", "turn_off", "toggle", "reload"],
            "input_select": ["select_option", "set_options", "reload"],
            "input_boolean": ["turn_on", "turn_off", "toggle", "reload"],
            "input_number": ["set_value", "increment", "decrement", "reload"],
            "input_text": ["set_value", "reload"],
            "input_datetime": ["set_datetime", "reload"],
            "input_button": ["press", "reload"],
            "media_player": ["turn_on", "turn_off", "volume_up", "volume_down", "media_play_pause"],
            "automation": ["trigger", "turn_on", "turn_off", "reload"],
            "scene": ["turn_on", "reload", "apply"],
            "group": ["reload", "set"],
            "template": ["reload"],
            "homeassistant": ["reload_core_config", "restart"],
            "frontend": ["reload_themes", "set_theme"],
            "counter": ["increment", "reset", "reload"],
            "timer": ["start", "cancel", "reload"],
            "notify": ["send_message"],
            "tts": ["speak"],
            "switch": ["turn_on", "turn_off", "toggle"],
            "select": ["select_option"],
            "number": ["set_value"],
            "button": ["press"],
        }
        self.log: list[str] = []
        default = {"server_port": 8123, "use_x_forwarded_for": False, "trusted_proxies": []}
        self.http = {
            "stable": dict(default),
            "pending": None,
            "active": "stable",
            "default": default,
        }
        self.restarts = 0
        # Assist (0.31): the LLM server's answer, its entry's subentries, what
        # Assist sees, the pipelines (Home Assistant's own English one at birth)
        self.ollama_down = False
        # a Wyoming server announcing speech to text AND text to speech from one
        # door (the bridge wyoming_openai in front of a standard speech server,
        # 0.37): its hosts; the entry is titled with the server's own word
        self.bridges = set()
        self.subentries: dict[str, list] = {}
        self.exposed: dict[str, dict] = {}
        self.pipelines: list[dict] = [
            {
                "id": "p0",
                "name": "Home Assistant",
                "language": "en",
                "conversation_engine": "conversation.home_assistant",
                "conversation_language": "en",
                "stt_engine": None,
                "stt_language": None,
                "tts_engine": None,
                "tts_language": None,
                "tts_voice": None,
                "wake_word_entity": None,
                "wake_word_id": None,
                "prefer_local_intents": False,
            }
        ]
        self.preferred = "p0"

    # --- the subentry flows (0.31): an LLM entry's conversation agent ---
    def _sub_form(self, fid, flow):
        entry_id, _stype = flow["handler"]
        current = next(
            (
                s
                for s in self.subentries.get(entry_id, [])
                if s["subentry_id"] == flow.get("subentry_id")
            ),
            None,
        )
        suggested = (current or {}).get("_data", {}).get("prompt") or HA_PROMPT
        schema = [
            {"name": "model", "required": True, "default": "qwen3:4b-instruct"},
            {"name": "prompt", "optional": True, "description": {"suggested_value": suggested}},
            {"name": "llm_hass_api", "optional": True},
            {"name": "num_ctx", "optional": True},
            {"name": "max_history", "optional": True},
            {"name": "keep_alive", "optional": True},
            {"name": "think", "optional": True},
        ]
        if current is None:
            schema.insert(0, {"name": "name", "required": True, "default": "Ollama Conversation"})
        return self._form(fid, "set_options", schema)

    def _sub_continue(self, fid, flow, body):
        entry_id, stype = flow["handler"]
        self.flows.pop(fid, None)
        if flow.get("subentry_id"):
            for s in self.subentries.get(entry_id, []):
                if s["subentry_id"] == flow["subentry_id"]:
                    s["_data"] = dict(body)
            return 200, {"type": "abort", "flow_id": fid, "reason": "reconfigure_successful"}
        self.n += 1
        sub = {
            "subentry_id": f"s{self.n}",
            "subentry_type": stype,
            "title": body.get("name", "Ollama Conversation"),
            "unique_id": None,
            "_data": dict(body),
        }
        self.subentries.setdefault(entry_id, []).append(sub)
        return 200, {"type": "create_entry", "flow_id": fid, "title": sub["title"]}

    # --- the flows, per handler ---
    def _entry(self, domain, title, data):
        self.n += 1
        e = {
            "entry_id": f"e{self.n}",
            "domain": domain,
            "title": title,
            "source": "user",
            "state": "loaded",
            "_data": data,
        }
        self.entries.setdefault(domain, []).append(e)
        return e

    def _create(self, fid, flow, title, data=None):
        e = self._entry(flow["handler"], title, data or {})
        self.flows.pop(fid, None)
        self.progress = [p for p in self.progress if p["flow_id"] != fid]
        return 200, {"type": "create_entry", "flow_id": fid, "title": title, "result": e}

    def _form(self, fid, step, schema, errors=None):
        return 200, {
            "type": "form",
            "flow_id": fid,
            "step_id": step,
            "data_schema": schema,
            "errors": errors or {},
        }

    def _start(self, fid, flow):
        d = flow["handler"]
        if d == "mqtt":
            fields = ["broker", "port", "username", "password"]
            return self._form(
                fid,
                "broker",
                [{"name": f, "required": True} for f in fields]
                + [{"name": "protocol", "required": True, "default": "5"}]
                + [
                    {
                        "name": "other_settings",
                        "type": "expandable",
                        "required": True,
                        "schema": [
                            {"name": "set_client_cert", "required": True},
                            {"name": "set_ca_cert", "required": True},
                            {"name": "transport", "required": True, "default": "tcp"},
                            {"name": "client_id", "optional": True},
                        ],
                    }
                ],
            )
        if d == "matter":
            if self.entries.get(d):
                self.flows.pop(fid)
                return 200, {"type": "abort", "flow_id": fid, "reason": "already_configured"}
            return self._form(
                fid,
                "manual",
                [{"name": "url", "required": True, "default": "ws://localhost:5580/ws"}],
            )
        if d == "otbr":
            if self.entries.get(d):
                self.flows.pop(fid)
                return 200, {"type": "abort", "flow_id": fid, "reason": "already_configured"}
            return self._form(fid, "user", [{"name": "url", "required": True}])
        if d == "ollama":
            return self._form(
                fid,
                "user",
                [{"name": "url", "required": True}, {"name": "api_key", "optional": True}],
            )
        if d == "wyoming":
            return self._form(
                fid,
                "user",
                [{"name": "host", "required": True}, {"name": "port", "required": True}],
            )
        if d == "ipp":
            return self._form(
                fid,
                "user",
                [
                    {"name": "host", "required": True},
                    {"name": "port", "required": True, "default": 631},
                    {"name": "base_path", "required": True, "default": "/ipp/print"},
                    {"name": "ssl", "required": True, "default": False},
                    {"name": "verify_ssl", "required": True, "default": False},
                ],
            )
        if d in ("heos", "cast"):
            if self.entries.get(d):
                self.flows.pop(fid)
                return 200, {"type": "abort", "flow_id": fid, "reason": "single_instance_allowed"}
            if d == "cast":
                return self._form(fid, "user", [])
            return self._form(fid, "user", [{"name": "host", "required": True}])
        if d == "androidtv_remote":
            return self._form(fid, "user", [{"name": "host", "required": True}])
        if d in OAUTH:
            if d == "home_connect" and not [c for c in self.credentials if c["domain"] == d]:
                self.flows.pop(fid)
                return 200, {"type": "abort", "flow_id": fid, "reason": "missing_credentials"}
            flow["step"] = "auth"
            return 200, {
                "type": "external",
                "flow_id": fid,
                "step_id": "auth",
                "url": f"https://vendor.example/authorize?state={fid}",
            }
        return self._form(fid, "user", [])  # a confirm-only form

    def _continue(self, fid, flow, body):
        d = flow["handler"]
        if flow.get("step") == "zeroconf_confirm":  # a discovered flow: confirm, no fields
            return self._create(fid, flow, flow.get("title", d), {})
        if d == "mqtt":
            section = body.get("other_settings")
            if section is None or body.get("protocol") is None:
                return 400, {"errors": {"other_settings": "required key not provided"}}
            missing = [
                k for k in ("set_client_cert", "set_ca_cert", "transport") if k not in section
            ]
            if missing:
                return 400, {
                    "errors": {"base": [f"required key not provided @ {k}" for k in missing]}
                }
            if body.get("broker") != "127.0.0.1":
                return self._form(fid, "broker", [], {"base": "cannot_connect"})
            return self._create(fid, flow, body["broker"], body)
        if d == "ipp":
            if body.get("host") in self.off:
                return self._form(
                    fid, "user", [{"name": "host", "required": True}], {"base": "cannot_connect"}
                )
            return self._create(fid, flow, body["host"], body)
        if d == "matter":
            if self.matter_down:
                return self._form(
                    fid, "manual", [{"name": "url", "required": True}], {"base": "cannot_connect"}
                )
            return self._create(fid, flow, "Matter", body)
        if d == "otbr":
            if self.otbr_down:
                return self._form(
                    fid, "user", [{"name": "url", "required": True}], {"base": "cannot_connect"}
                )
            return self._create(fid, flow, "Open Thread Border Router", body)
        if d == "ollama":
            if any(e["_data"].get("url") == body.get("url") for e in self.entries.get(d, [])):
                self.flows.pop(fid)
                return 200, {"type": "abort", "flow_id": fid, "reason": "already_configured"}
            if self.ollama_down:
                return self._form(
                    fid, "user", [{"name": "url", "required": True}], {"base": "cannot_connect"}
                )
            return self._create(fid, flow, body["url"], body)  # the entry's title is its url
        if d == "wyoming":
            if body.get("host") in self.off:
                return self._form(
                    fid, "user", [{"name": "host", "required": True}], {"base": "cannot_connect"}
                )
            # the entry's title is the server's own name; a speech server's
            # entity lands with the setup, keyed on the entry (unique_id
            # <entry>-stt / -tts); a satellite (10700, the witness's) holds none
            port = int(body["port"])
            if body.get("host") in self.bridges:
                # one door, both verbs: the integration loads the stt AND the
                # tts platform from the one entry (read in its data.py)
                kinds, title = ("stt", "tts"), "openai"
            elif port not in (10300, 10200):
                return self._create(fid, flow, "Satellite témoin", body)
            else:
                kinds, title = (
                    (("stt",), "faster-whisper") if port == 10300 else (("tts",), "piper")
                )
            status, out = self._create(fid, flow, title, body)
            entry_id = out["result"]["entry_id"]
            for kind in kinds:
                self.entities.append(
                    {
                        "entity_id": f"{kind}.{title.replace('-', '_')}",
                        "platform": "wyoming",
                        "unique_id": f"{entry_id}-{kind}",
                        "config_entry_id": entry_id,
                    }
                )
            return status, out
        if d == "heos":
            if body.get("host") in self.off:
                return self._form(
                    fid, "user", [{"name": "host", "required": True}], {"base": "cannot_connect"}
                )
            return self._create(fid, flow, "HEOS System", body)
        if d == "androidtv_remote":
            if flow.get("step") == "pair":
                if body.get("pin") != self.pin:
                    return self._form(
                        fid, "pair", [{"name": "pin", "required": True}], {"base": "invalid_auth"}
                    )
                return self._create(fid, flow, "TV", flow.get("data"))
            if body.get("host") in self.off:
                return self._form(
                    fid, "user", [{"name": "host", "required": True}], {"base": "cannot_connect"}
                )
            flow["step"] = "pair"
            flow["data"] = body
            self.pin_shown += 1  # the screen shows a PIN from here
            return self._form(fid, "pair", [{"name": "pin", "required": True}])
        return self._create(fid, flow, d, body)

    def _external_state(self, fid, flow):
        if fid in self.consents:
            return self._create(fid, flow, "regie", {"token": "t"})
        return 200, {
            "type": "external",
            "flow_id": fid,
            "step_id": "auth",
            "url": f"https://vendor.example/authorize?state={fid}",
        }

    def consent(self, fid):
        """The person consented: the brain's callback marks the step done and
        fires the event the frontend (and the walker) listens to."""
        self.consents.add(fid)
        self.queue.append(
            {
                "event_type": "data_entry_flow_progressed",
                "data": {"handler": self.flows[fid]["handler"], "flow_id": fid, "refresh": True},
            }
        )

    def matter_node(self, serial, mac, *, vendor="Example", model="Bulb A19", domains=("light",)):
        """A Matter node the phone commissioned: its device (keyed on the
        serial), one entity per domain named the integration's way."""
        self.n += 1
        node = self.n
        dev = {
            "id": f"dev{node}",
            "identifiers": [["matter", f"deviceid_00000000000000FF-{node}-MatterNodeDevice"]]
            + ([["matter", f"serial_{serial}"]] if serial else []),
            "connections": [],
            "serial_number": serial,
            "manufacturer": vendor,
            "model": model,
            "name": f"{model}",
            "name_by_user": None,
            "area_id": None,
            "via_device_id": None,
            "created_at": float(node),
        }
        self.devices.append(dev)
        for d in domains:
            self.entities.append(
                {
                    "entity_id": f"{d}.{model.lower().replace(' ', '_')}_{node}",
                    "device_id": dev["id"],
                    "platform": "matter",
                    "entity_category": None,
                    "disabled_by": None,
                }
            )
        self.entities.append(
            {
                "entity_id": f"update.{model.lower().replace(' ', '_')}_{node}_firmware",
                "device_id": dev["id"],
                "platform": "matter",
                "entity_category": "config",
                "disabled_by": None,
            }
        )
        dev["_mac"] = mac
        dev["_fabrics"] = [(1, "Google LLC"), (2, "Test Vendor")]  # the phone's stack + ours
        return dev

    def network_device(self, mac, name, domains=("media_player",), platform="cast", entry=None):
        """A network thing's device, keyed on its hardware address (or on the
        config entry it came with, when it has no address to give)."""
        self.n += 1
        node = self.n
        dev = {
            "id": f"dev{node}",
            "identifiers": [[platform, f"{platform}-{node}"]],
            "connections": [["mac", mac]] if mac else [],
            "config_entries": [entry["entry_id"]] if entry else [],
            "serial_number": None,
            "manufacturer": "Vendor",
            "model": name,
            "name": name,
            "name_by_user": None,
            "area_id": None,
            "via_device_id": None,
        }
        self.devices.append(dev)
        for d in domains:
            self.entities.append(
                {
                    "entity_id": f"{d}.{name.lower().replace(' ', '_')}_{node}",
                    "device_id": dev["id"],
                    "platform": platform,
                    "entity_category": None,
                    "disabled_by": None,
                }
            )
        return dev

    def bridge_device(self, ieee, domains=("light",), prefix="zigbee2mqtt"):
        """A Zigbee device as the bridge announces it at the INTERVIEW: its
        identifier carries the radio address behind the instance's prefix,
        and everything it is called is that address — the name the walk
        renames a moment later, and the entity id Home Assistant then keeps
        for ever. Every device also brings a diagnostic the rename ignores."""
        self.n += 1
        dev = {
            "id": f"dev{self.n}",
            "identifiers": [["mqtt", f"{prefix}_{ieee}"]],
            "connections": [],
            "config_entries": [],
            "serial_number": None,
            "manufacturer": "IKEA",
            "model": "TRADFRI bulb",
            "name": ieee,
            "name_by_user": None,
            "area_id": None,
            "via_device_id": None,
        }
        self.devices.append(dev)
        for d in domains:
            self.entities.append(
                {
                    "entity_id": f"{d}.{ieee}",
                    "device_id": dev["id"],
                    "platform": "mqtt",
                    "entity_category": None,
                    "disabled_by": None,
                }
            )
        self.entities.append(
            {
                "entity_id": f"sensor.{ieee}_linkquality",
                "device_id": dev["id"],
                "platform": "mqtt",
                "entity_category": "diagnostic",
                "disabled_by": None,
            }
        )
        return dev

    def discover(self, domain, unique_id, title, step="zeroconf_confirm"):
        """A discovered flow, the way zeroconf leaves one waiting for a confirm."""
        self.n += 1
        fid = f"disc{self.n}"
        self.flows[fid] = {"handler": domain, "step": step, "title": title}
        self.progress.append(
            {
                "flow_id": fid,
                "handler": domain,
                "context": {"source": "zeroconf", "unique_id": unique_id},
                "step_id": step,
            }
        )
        return fid

    # --- REST ---
    def _authed(self):
        return self.token in self.tokens

    def get(self, path, auth=True):
        self.log.append(f"GET {path}")
        if path == "/api/onboarding":
            if all(self.onboarded.values()):
                return 404, "404: Not Found"  # the views are gone once every step is done
            return 200, [{"step": k, "done": v} for k, v in self.onboarded.items()]
        if auth and not self._authed():
            return 401, {"message": "Unauthorized"}
        if path == "/api/":
            return 200, {"message": "API running."}
        if path == "/api/config":
            return 200, {"version": self.version, "state": "RUNNING", "config_dir": "/config"}
        if path == "/api/services":
            return 200, [
                {"domain": d, "services": dict.fromkeys(s)} for d, s in self.services.items()
            ]
        if path == "/api/states":
            return 200, [
                {"entity_id": e, "state": s, "attributes": self.attributes.get(e, {})}
                for e, s in self.states.items()
            ]
        if path.startswith("/api/logbook/"):
            import datetime as dt
            import urllib.parse

            start_s, _, query = path[len("/api/logbook/") :].partition("?")
            start = dt.datetime.fromisoformat(urllib.parse.unquote(start_s))
            q = urllib.parse.parse_qs(query)
            end = dt.datetime.fromisoformat(q["end_time"][0]) if q.get("end_time") else None
            entity = q.get("entity", [None])[0]
            return 200, [
                e
                for e in self.logbook
                if (entity is None or e.get("entity_id") == entity)
                and start <= dt.datetime.fromisoformat(e["when"])
                and (end is None or dt.datetime.fromisoformat(e["when"]) <= end)
            ]
        if path.startswith("/api/states/"):
            entity = path.rsplit("/", 1)[1]
            if entity in self.states:
                out = {"entity_id": entity, "state": self.states[entity]}
                if entity in self.attributes:
                    out["attributes"] = self.attributes[entity]
                if entity in self.changed:
                    out["last_changed"] = self.changed[entity]
                return 200, out
            if entity.split(".")[0] not in (
                "input_datetime",
                "input_select",
                "input_boolean",
                "input_number",
                "input_text",
                "input_button",
            ):
                return 404, {"message": "Entity not found."}
            fresh = {
                "input_datetime": "00:00:00",
                "input_select": "home",
                "input_boolean": "off",
                "input_number": "0.0",  # a fresh number helper reads its minimum
                "input_text": "",
                "input_button": "unknown",  # never pressed
            }[entity.split(".")[0]]
            return 200, {"entity_id": entity, "state": self.states.get(entity, fresh)}
        if path.startswith("/api/config/config_entries/entry?domain="):
            return 200, [
                {k: v for k, v in e.items() if k != "_data"}
                for e in self.entries.get(path.split("=")[1], [])
            ]
        if path.startswith(SUBFLOWS + "/"):
            fid = path.rsplit("/", 1)[1]
            if fid not in self.flows:
                return 404, {"message": "Invalid flow specified"}
            return self._sub_form(fid, self.flows[fid])
        if path.startswith(FLOWS + "/"):
            fid = path.rsplit("/", 1)[1]
            if fid not in self.flows:
                return 404, {"message": "Invalid flow specified"}
            flow = self.flows[fid]
            if flow.get("step") == "auth":
                return self._external_state(fid, flow)
            if flow.get("step") == "zeroconf_confirm":
                return self._form(fid, "zeroconf_confirm", [])
            return self._start(fid, flow)
        raise AssertionError(path)

    def post(self, path, body, auth=True):
        self.log.append(f"POST {path}")
        if path == "/api/onboarding/users":
            if self.onboarded["user"]:
                return 403, {"message": "User step already done"}
            self.users[body["username"]] = body["password"]
            self.onboarded["user"] = True
            self.codes["code1"] = body["client_id"]
            return 200, {"auth_code": "code1"}
        if path == "/auth/login_flow":
            return 200, {"flow_id": "lf1", "step_id": "init"}
        if path == "/auth/login_flow/lf1":
            if self.users.get(body["username"]) != body["password"]:
                return 200, {"type": "form", "errors": {"base": "invalid_auth"}}
            self.codes["code2"] = body["client_id"]
            return 200, {"type": "create_entry", "result": "code2"}
        if auth and not self._authed():
            return 401, {"message": "Unauthorized"}
        if path.startswith("/api/onboarding/"):
            step = path.rsplit("/", 1)[1]
            if self.onboarded[step]:
                return 403, {"message": "already done"}
            self.onboarded[step] = True
            return 200, {} if step != "integration" else {"auth_code": "x"}
        if path == "/api/config/core/check_config":
            return 200, {"result": self.config_result, "errors": None, "warnings": None}
        if path == "/api/services/frontend/set_theme":
            self.default_theme = body["name"]
            self.default_dark_theme = body.get("name_dark")
            return 200, []
        if path.startswith("/api/services/"):
            if path.endswith("/turn_on") and body["entity_id"].startswith("input_boolean."):
                self.states[body["entity_id"]] = "on"
            elif path.endswith("/turn_off") and body["entity_id"].startswith("input_boolean."):
                self.states[body["entity_id"]] = "off"
            else:
                value = body.get("time") or body.get("option")
                if "value" in body:
                    value = str(body["value"])
                self.states[body["entity_id"]] = value
            return 200, []
        if path == SUBFLOWS:
            self.n += 1
            fid = f"subflow{self.n}"
            entry_id = body["handler"][0]
            assert any(e["entry_id"] == entry_id for es in self.entries.values() for e in es)
            self.flows[fid] = {
                "handler": list(body["handler"]),
                "subentry_id": body.get("subentry_id"),
            }
            return self._sub_form(fid, self.flows[fid])
        if path.startswith(SUBFLOWS + "/"):
            fid = path.rsplit("/", 1)[1]
            if fid not in self.flows:
                return 404, {"message": "Invalid flow specified"}
            return self._sub_continue(fid, self.flows[fid], body)
        if path == FLOWS:
            self.n += 1
            fid = f"flow{self.n}"
            self.flows[fid] = {"handler": body["handler"]}
            return self._start(fid, self.flows[fid])
        if path.startswith(FLOWS + "/"):
            fid = path.rsplit("/", 1)[1]
            if fid not in self.flows:
                return 404, {"message": "Invalid flow specified"}
            return self._continue(fid, self.flows[fid], body)
        raise AssertionError(path)

    def delete(self, path):
        self.log.append(f"DELETE {path}")
        if path.startswith("/api/config/config_entries/entry/"):
            entry_id = path.rsplit("/", 1)[1]
            for domain, items in self.entries.items():
                if any(e["entry_id"] == entry_id for e in items):
                    self.entries[domain] = [e for e in items if e["entry_id"] != entry_id]
                    self.entities = [
                        e for e in self.entities if e.get("config_entry_id") != entry_id
                    ]
                    return 200, {"require_restart": False}
            return 404, {"message": "Invalid entry specified"}
        fid = path.rsplit("/", 1)[1]
        if self.flows.pop(fid, None) is None:
            return 404, {"message": "Invalid flow specified"}
        self.progress = [p for p in self.progress if p["flow_id"] != fid]
        return 200, {"message": "Flow aborted"}

    def post_form(self, path, fields):
        assert path == "/auth/token" and fields["code"] in self.codes
        tok = f"access-{fields['code']}-{len(self.tokens)}"
        self.tokens[tok] = "session"
        return 200, {"access_token": tok, "refresh_token": "r", "expires_in": 1800}

    @contextmanager
    def ws(self):
        assert self._authed(), "websocket without a valid token"
        yield FakeWs(self)

    def ws_call(self, type_, payload):
        self.log.append(f"WS {type_}")
        if type_ == "auth/refresh_tokens":
            return list(self.llat)
        if type_ == "auth/long_lived_access_token":
            self.n += 1
            tok = f"llat-{payload['client_name']}-{self.n}"
            self.tokens[tok] = "llat"
            self.llat.append(
                {
                    "id": str(self.n),
                    "client_name": payload["client_name"],
                    "type": "long_lived_access_token",
                }
            )
            return tok
        if type_ == "auth/delete_refresh_token":
            self.llat = [t for t in self.llat if t["id"] != payload["refresh_token_id"]]
            return None
        if type_ == "config/floor_registry/list":
            return list(self.floors)
        if type_ == "config/floor_registry/create":
            self.n += 1
            f = {
                "floor_id": f"f{self.n}",
                "name": payload["name"],
                "aliases": payload["aliases"],
                "level": payload.get("level"),
            }
            self.floors.append(f)
            return f
        if type_ == "config/floor_registry/update":
            for f in self.floors:
                if f["floor_id"] == payload["floor_id"]:
                    f.update({k: v for k, v in payload.items() if k != "floor_id"})
                    return f
        if type_ == "config/area_registry/list":
            return list(self.areas)
        if type_ == "config/area_registry/create":
            self.n += 1
            a = {
                "area_id": payload["name"].lower().replace(" ", "_"),
                "name": payload["name"],
                "aliases": payload["aliases"],
                "floor_id": payload.get("floor_id"),
                "icon": payload.get("icon"),
            }
            self.areas.append(a)
            return a
        if type_ == "config/area_registry/update":
            for a in self.areas:
                if a["area_id"] == payload["area_id"]:
                    a.update({k: v for k, v in payload.items() if k != "area_id"})
                    return a
        if type_ == "get_config":
            return {"state": "RUNNING", "version": self.version}
        if type_ == "repairs/list_issues":
            return {"issues": list(self.issues)}
        if type_ == "system_log/list":
            return list(self.syslog)
        if type_ == "http/config":
            h = self.http
            return {
                "stable": h["stable"],
                "pending": h["pending"],
                "active_config_type": h["active"],
                "default": h["default"],
                "revert_at": None,
            }
        if type_ == "http/config/configure":
            conf = dict(payload["config"])
            assert "server_port" in conf, "the whole config, not a patch"
            changed = conf != self.http["pending"]
            self.http["pending"] = conf
            if changed:
                self.restarts += 1
                self.http["active"] = "pending"  # the restart, instantly
            return {"restart": changed}
        if type_ == "http/config/promote":
            assert self.http["pending"] and self.http["active"] == "pending"
            self.http["stable"] = self.http["pending"]
            self.http["pending"] = None
            self.http["active"] = "stable"
            return None
        if type_ == "backup/config/info":
            return {"config": self.backup_cfg}
        if type_ == "backup/config/update":
            for k, v in payload.items():
                if isinstance(v, dict):
                    self.backup_cfg[k].update(v)
                else:
                    self.backup_cfg[k] = v
            return None
        if type_ == "application_credentials/config":
            return {"integrations": {d: {} for d in OAUTH}}
        if type_ == "application_credentials/list":
            return list(self.credentials)
        if type_ == "application_credentials/create":
            self.n += 1
            item = {"id": f"c{self.n}", **payload}
            self.credentials.append(item)
            return item
        if type_ == "frontend/get_translations":
            (domain,) = payload["integration"]
            res = {f"component.{domain}.config.step.user.data.host": "Host"}
            if domain == "androidtv_remote":
                res[f"component.{domain}.config.step.pair.data.pin"] = "PIN"
            return {"resources": res}
        if type_ == "manifest/get":
            return {
                "domain": payload["integration"],
                "iot_class": IOT_CLASS.get(payload["integration"], "local_push"),
            }
        if type_ == "config_entries/flow/progress":
            return list(self.progress)
        if type_ == "config/device_registry/list":
            return [{k: v for k, v in d.items() if not k.startswith("_")} for d in self.devices]
        if type_ == "config/device_registry/update":
            for d in self.devices:
                if d["id"] == payload["device_id"]:
                    d.update({k: v for k, v in payload.items() if k != "device_id"})
                    return d
            raise AssertionError(payload)
        if type_ == "config/entity_registry/list":
            # the list is the compact row: no aliases (HA 2026.8, read live)
            return [{k: v for k, v in e.items() if k != "aliases"} for e in self.entities]
        if type_ == "config/entity_registry/get":
            for e in self.entities:
                if e["entity_id"] == payload["entity_id"]:
                    return dict(e)
            raise HouseError("config/entity_registry/get: not_found — Entity not found")
        if type_ == "config/entity_registry/remove":
            self.entities = [e for e in self.entities if e["entity_id"] != payload["entity_id"]]
            return None
        if type_ == "config/entity_registry/update":
            if "new_entity_id" in payload and any(
                e["entity_id"] == payload["new_entity_id"] for e in self.entities
            ):
                raise HouseError("config/entity_registry/update: invalid_info — already exists")
            for e in self.entities:
                if e["entity_id"] == payload["entity_id"]:
                    if "new_entity_id" in payload:
                        e["entity_id"] = payload["new_entity_id"]
                    skip = ("entity_id", "new_entity_id")
                    e.update({k: v for k, v in payload.items() if k not in skip})
                    return {"entity_entry": e}
            raise AssertionError(payload)
        if type_ == "matter/commission":
            node = self.commissionable.pop(payload["code"], None)
            if node is None:
                raise HouseError("matter/commission: unknown_error — Commissioning failed")
            assert payload.get("network_only") is True
            self.commissioned.append(payload["code"])
            self.matter_node(**node)
            return None
        if type_ == "matter/node_diagnostics":
            dev = next(d for d in self.devices if d["id"] == payload["device_id"])
            return {
                "node_id": 1,
                "network_type": "wifi",
                "mac_address": dev.get("_mac"),
                "ip_adresses": ["fe80::1%eth0"] if dev.get("_mac") else [],  # no-environment: ok
                "available": True,
                "active_fabrics": [
                    {"fabric_index": i, "vendor_name": v} for i, v in dev.get("_fabrics", [])
                ],
                "active_fabric_index": 2,
            }
        if type_ == "matter/remove_matter_fabric":
            dev = next(d for d in self.devices if d["id"] == payload["device_id"])
            dev["_fabrics"] = [f for f in dev["_fabrics"] if f[0] != payload["fabric_index"]]
            return None
        if type_ == "subscribe_events":
            return None
        if type_ == "frontend/get_themes":
            return {
                "themes": self.themes,
                "default_theme": self.default_theme,
                "default_dark_theme": self.default_dark_theme,
            }
        if type_ == "lovelace/dashboards/list":
            return list(self.dashboards)
        if type_ == "lovelace/dashboards/create":
            item = {"id": payload["url_path"], "mode": "storage", **payload}
            self.dashboards.append(item)
            return item
        if type_ == "lovelace/config/save":
            self.dashboard_configs[payload.get("url_path")] = payload["config"]
            return None
        if type_ == "lovelace/config":
            if payload.get("url_path") not in self.dashboard_configs:
                raise HouseError("config_not_found: No config found.")
            return self.dashboard_configs[payload["url_path"]]
        if type_ == "lovelace/resources":
            return list(self.resources)
        if type_ == "lovelace/resources/create":
            item = {
                "id": f"r{len(self.resources) + 1}",
                "type": payload["res_type"],
                "url": payload["url"],
            }
            self.resources.append(item)
            return item
        if type_ == "lovelace/resources/update":
            for r in self.resources:
                if r["id"] == payload["resource_id"]:
                    r.update({k: v for k, v in payload.items() if k == "url"})
                    if "res_type" in payload:
                        r["type"] = payload["res_type"]
                    return r
            raise AssertionError(payload)
        if type_ == "lovelace/resources/delete":
            self.resources = [r for r in self.resources if r["id"] != payload["resource_id"]]
            return None
        # Assist (0.31)
        if type_ == "config_entries/subentries/list":
            return [
                {k: v for k, v in s.items() if k != "_data"}
                for s in self.subentries.get(payload["entry_id"], [])
            ]
        if type_ == "homeassistant/expose_entity/list":
            return {"exposed_entities": {k: dict(v) for k, v in self.exposed.items()}}
        if type_ == "homeassistant/expose_entity":
            assert payload["assistants"] == ["conversation"] and payload["entity_ids"]
            for eid in payload["entity_ids"]:
                # the list's shape: a bool per assistant (HA 2026.8, read live)
                self.exposed.setdefault(eid, {})["conversation"] = payload["should_expose"]
            return None
        if type_ == "stt/engine/list":
            return {
                "providers": [
                    {"engine_id": e["entity_id"], "supported_languages": ["en", "fr", "de"]}
                    for e in self.entities
                    if e["entity_id"].startswith("stt.")
                ]
            }
        if type_ == "tts/engine/get":
            assert any(e["entity_id"] == payload["engine_id"] for e in self.entities)
            return {
                "provider": {"engine_id": payload["engine_id"], "supported_languages": ["fr_FR"]}
            }
        if type_ == "tts/engine/voices":
            assert payload["language"] == "fr_FR"
            return {
                "voices": [
                    {"voice_id": "fr_FR-siwis-medium", "name": "siwis"},
                    {"voice_id": "fr_FR-upmc-medium", "name": "upmc"},
                ]
            }
        if type_ == "assist_pipeline/pipeline/list":
            return {
                "pipelines": [dict(p) for p in self.pipelines],
                "preferred_pipeline": self.preferred,
            }
        if type_ == "assist_pipeline/pipeline/create":
            missing = [k for k in self.pipelines[0] if k not in payload and k != "id"]
            assert not missing, f"the whole pipeline, not a patch: {missing}"
            self.n += 1
            item = {"id": f"p{self.n}", **payload}
            self.pipelines.append(item)
            return dict(item)
        if type_ == "assist_pipeline/pipeline/update":
            for p in self.pipelines:
                if p["id"] == payload["pipeline_id"]:
                    p.update({k: v for k, v in payload.items() if k != "pipeline_id"})
                    return dict(p)
            raise AssertionError(payload)
        if type_ == "assist_pipeline/pipeline/set_preferred":
            assert any(p["id"] == payload["pipeline_id"] for p in self.pipelines)
            self.preferred = payload["pipeline_id"]
            return None
        # the palette's store (0.42, the rules with it 0.43): the doors the
        # Atelier and the pull use
        if type_ == "regie/palettes/list":
            return {
                "palettes": {k: dict(v) for k, v in self.palettes.items()},
                "source": "today",
                "auto": "Auto",
                "rules": self.palette_rules or self.palette_file_rules,
                "rules_files": self.palette_file_rules,
                "rules_moved": self.palette_rules is not None,
                "rules_seed": self.palette_rules_seed,
            }
        if type_ == "regie/palettes/rules":
            from regie import palette as palette_mod

            rules = payload.get("rules")
            if rules is None:  # no block: the document is freed, the files stand
                self.palette_rules = self.palette_rules_seed = None
            else:
                if self.palette_rules is None:  # stamped at BIRTH, never again
                    self.palette_rules_seed = self.palette_file_rules
                self.palette_rules = palette_mod.rules_normal(rules)
            return {"rules": self.palette_rules, "moved": self.palette_rules is not None}
        if type_ == "regie/palettes/save":
            from regie import palette as palette_mod

            doc = palette_mod.store_clean(payload["palette"])
            pid = payload.get("palette_id") or palette_mod.slug(doc["label"])
            self.palettes[pid] = doc
            return {"palette_id": pid, "palette": doc}
        if type_ == "regie/palettes/delete":
            return {"deleted": self.palettes.pop(payload["palette_id"], None) is not None}
        raise AssertionError(type_)


def states(steps):
    return {s.name: s.state for s in steps}


def entry_titles(ha, domain):
    return [e["title"] for e in ha.entries.get(domain, [])]


@pytest.fixture(autouse=True)
def _door_answers(monkeypatch):
    """The witness's door (https://home.example.com) answers 200 through the proxy."""
    monkeypatch.setattr("regie.apply.probe", lambda url, via=None: 200)
    monkeypatch.setattr("regie.apply.time.sleep", lambda s: None)


@pytest.fixture(autouse=True)
def _no_llm_server(monkeypatch):
    """No LLM server answers in a test (the witness's is 192.0.2.50): the
    agent's step waits, and the suite never reaches for the network. The
    `models` fixture below hands a server that holds the witness's model."""
    monkeypatch.setattr("regie.apply.Conductor.assist_models", lambda self, url: None)


@pytest.fixture
def with_oven(house_with):
    """The witness plus a cloud oven (Home Connect) and a HEOS receiver."""

    def add(d):
        d["things"].append(
            {
                "id": "kitchen_oven",
                "area": "kitchen",
                "kind": "oven",
                "via": "wifi",
                "host": "192.0.2.33",
                "mac": "00:00:5e:00:53:33",
                "integration": "home_connect",
            }
        )
        d["things"].append(
            {
                "id": "living_receiver",
                "area": "living",
                "kind": "receiver",
                "via": "wifi",
                "host": "192.0.2.24",
                "integration": "heos",
            }
        )

    return load_house(house_with(add))


def test_a_fresh_brain_is_onboarded_and_furnished(witness, secrets, tmp_path):
    ha = FakeHA()
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    st = states(steps)
    assert st["owner"] == "changed" and ha.users == {"gardien": "example-owner-password"}
    assert all(ha.onboarded.values())
    assert st["token regie"] == "changed" and st["token scraper"] == "changed"
    assert (tmp_path / ".regie/tokens/regie").read_text().startswith("llat-regie-")
    assert (tmp_path / ".regie/tokens/scraper").read_text().startswith("llat-regie:scraper-")
    assert (tmp_path / ".regie/tokens/regie").stat().st_mode & 0o777 == 0o600
    assert [f["name"] for f in ha.floors] == ["Rez-de-chaussée", "Étage"]
    assert {a["aliases"][0] for a in ha.areas} == {
        "hall",
        "living",
        "kitchen",
        "bedroom_a",
        "bedroom_b",
        "spare",  # a parking room is a room: its things are roomed, nothing acts on them
    }
    hall = next(a for a in ha.areas if a["aliases"] == ["hall"])
    assert hall["name"] == "Entrée" and hall["floor_id"] == ha.floors[0]["floor_id"]
    entry = ha.entries["mqtt"][0]["_data"]
    assert entry["username"] == "home" and entry["protocol"] == "5"
    assert entry["other_settings"] == {
        "set_client_cert": False,
        "set_ca_cert": "off",
        "transport": "tcp",
    }
    assert ha.backup_cfg["schedule"] == {"recurrence": "daily", "time": "04:00", "days": []}
    assert ha.backup_cfg["create_backup"]["password"] == "example-backup-password"
    # the reverse proxy: configured (a restart), then promoted in the same run
    assert st["http"] == "changed" and ha.restarts == 1
    assert ha.http["stable"]["trusted_proxies"] == ["192.0.2.2"] and ha.http["pending"] is None
    assert (
        ha.http["stable"]["use_x_forwarded_for"] is True
        and ha.http["stable"]["server_port"] == 8123
    )
    # the things' integrations: the printer's form answered from its row, the
    # confirm-only ones confirmed, the TV's PIN left to a hand
    assert st["entry kitchen_printer"] == "changed" and entry_titles(ha, "ipp") == ["192.0.2.32"]
    assert ha.entries["ipp"][0]["_data"] == {
        "host": "192.0.2.32",
        "port": 631,
        "base_path": "/ipp/print",
        "ssl": False,
        "verify_ssl": False,
    }
    assert st["entry kitchen_plug"] == "changed"
    # the TV is two things to Home Assistant: its cast entry made (one for every
    # cast on the lane - the puck's row is served by the same one), its remote a hand
    assert st["entry living_tv (cast)"] == "changed" and st["entry living_cast"] == "ok"
    assert len(ha.entries["cast"]) == 1
    assert st["entry living_tv (androidtv_remote)"] == "hand"
    assert ha.pin_shown == 0 and not ha.flows
    tv = next(s for s in steps if s.name == "entry living_tv (androidtv_remote)")
    assert tv.detail == "androidtv_remote: a pin on its screen — regie link living_tv"
    # Assist (0.31): the LLM's entry is made, its agent waits for a server no
    # test answers for, the exposure has nothing born to show yet, the pipeline
    # waits for the porter (a restart away) — the pack's own test furnishes them
    assert st["entry ollama"] == "changed" and st["agent ollama"] == "waiting"
    assert st["assist exposure"] == "ok" and st["assist pipeline"] == "waiting"
    assert st["assist rooms"] == "ok"  # nothing of the plan born yet: nothing to place
    hand = sum(1 for s in steps if s.state == "hand")
    # ok: the puck's cast row (served by the TV's entry), the exposure, the
    # rooms, the ears' and the mouth's engines (0.34: their entries answered),
    # and the day's rules (0.43: no document, so the house follows the files and
    # a fresh brain has nothing to seed for them — they were a `changed` group
    # of twenty-one helpers until 0.42)
    ok = sum(1 for s in steps if s.state == "ok")
    # waiting: the mesh (no Zigbee2MQTT answers in a test — the walk's own half
    # has its own file, test_zigbee.py), the LLM's agent, the pipeline, the
    # phone's mic (no device registered yet)
    waiting = sum(1 for s in steps if s.state == "waiting")
    assert ok == 6 and waiting == 4
    assert st["the day's rules"] == "ok"
    assert summary(steps, False) == (
        f"apply: {len(steps) - hand - ok - waiting} changed, 6 ok, {hand} by hand, "
        f"{waiting} waiting"
    )

    # the knobs: the files seed the helpers once (a fresh time helper reads
    # 00:00, not unknown — the conductor's own mark says it has spoken)
    assert st["knob house_period_morning"] == "changed" and st["knob house_mode"] == "changed"
    assert ha.states["input_datetime.house_period_evening"] == "18:00:00"
    assert ha.states["input_select.house_mode"] == "home"
    marks = json.loads((tmp_path / ".regie/knobs.json").read_text())
    assert marks["input_datetime.house_period_morning"] == "06:30"

    again = apply(witness, secrets, tmp_path, ha, check=False)
    assert set(states(again).values()) == {"ok", "hand", "waiting"}, states(again)
    assert states(again)["entry kitchen_printer"] == "ok"
    assert len(ha.entries["ipp"]) == 1 and len(ha.entries["cast"]) == 1  # keyed on the domain


def test_the_sensors_switch_is_born_on_and_then_the_familys(witness, secrets, tmp_path):
    """0.17: a room that senses gets its switch seeded ON once — a fresh
    helper reads off — and the family's off after that is kept."""
    ha = FakeHA()
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    assert states(steps)["knob hall_motion"] == "changed"
    assert ha.states["input_boolean.hall_motion"] == "on"
    assert "knob living_motion" not in states(steps), "no sensor there: no switch"
    ha.states["input_boolean.hall_motion"] = "off"  # the family's word
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    assert next(s for s in steps if s.name == "knob hall_motion").detail == (
        "off (born on, the family's since)"
    )


def test_a_ghost_of_ours_is_removed_and_a_live_one_or_a_persons_kept(
    witness, secrets, rendered_fresh
):
    """0.17 (13.34 g): an entity the house minted (unique id regie_*) that reads
    unavailable — a package rendered once and gone — is removed from the
    registry; one that lives, and a person's ghost, are not ours to touch.
    0.26.1: nor one that reads unavailable while a rendered package still
    names it — a role group whose only bulb is unplugged (the office's night
    group went with the ghosts on the brain, and its hands aimed at nothing)."""
    tmp_path = rendered_fresh
    packages = rendered_fresh / "home-assistant" / "packages"
    still = next(
        m.group(1)
        for f in sorted(packages.glob("*.yaml"))
        for m in [re.search(r"unique_id: (regie_\w+)", f.read_text())]
        if m
    )
    ha = FakeHA()
    for entity_id, uid, state in (
        ("automation.hall_motion_light_old", "regie_hall_hall_motion_motion_light", "unavailable"),
        ("automation.hall_motion", "regie_hall_motion", "on"),
        ("automation.mine", "a_persons_own", "unavailable"),
        ("light.waiting_for_its_bulb", still, "unavailable"),
    ):
        ha.entities.append(
            {
                "entity_id": entity_id,
                "device_id": None,
                "platform": "automation",
                "entity_category": None,
                "disabled_by": None,
                "unique_id": uid,
            }
        )
        ha.states[entity_id] = state
    ha.entities.append(
        {
            "entity_id": "binary_sensor.spare_occupied",
            "device_id": None,
            "platform": "template",
            "entity_category": None,
            "disabled_by": None,
            "unique_id": "regie_spare_occupied",
        }
    )  # no state at all: the same ghost
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    orphans = sorted(s.detail for s in steps if s.name == "orphan")
    assert orphans == [
        "automation.hall_motion_light_old removed (nothing renders it now)",
        "binary_sensor.spare_occupied removed (nothing renders it now)",
    ]
    ids = {e["entity_id"] for e in ha.entities}
    assert "automation.hall_motion_light_old" not in ids
    assert "binary_sensor.spare_occupied" not in ids
    assert {"automation.hall_motion", "automation.mine", "light.waiting_for_its_bulb"} <= ids


def test_a_knob_the_family_moved_is_read_and_kept(witness, secrets, tmp_path):
    """0.33 (the rule, pull.py — test_pull.py drills it): a knob the file
    declares a value for is kept when the phone moved it and NAMED so; a born
    one is the family's; the memory lost, a fresh helper has no word and the
    file leads."""
    ha = FakeHA()
    apply(witness, secrets, tmp_path, ha, check=False)
    ha.states["input_datetime.house_period_morning"] = "07:00:00"  # edited in the UI
    ha.states["input_select.house_mode"] = "cinema"
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    morning = next(s for s in steps if s.name == "knob house_period_morning")
    assert morning.state == "ok" and morning.detail == (
        "07:00 — edited on the phone (06:30 → 07:00), kept — not yet pulled: "
        "`regie pull home.yml knobs` writes it"
    )
    assert ha.states["input_datetime.house_period_morning"] == "07:00:00"
    assert ha.states["input_select.house_mode"] == "cinema"
    assert next(s for s in steps if s.name == "knob house_period_day").detail == (
        "09:00 — follows the files"
    )
    # the marks lost (a rebuilt brain): seeded again, the family's 07:00 overwritten
    (tmp_path / ".regie/knobs.json").unlink()
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    assert states(steps)["knob house_period_morning"] == "changed"
    assert ha.states["input_datetime.house_period_morning"] == "06:30:00"


def test_a_room_renamed_is_adopted_by_its_old_id_now_an_alias(
    witness, secrets, tmp_path, house_with
):
    """`salon` becomes `living_room` (the ids clean up): the live area keeps its
    Home Assistant id and its things; its aliases move, nothing is duplicated."""
    ha = FakeHA()
    apply(witness, secrets, tmp_path, ha, check=False)
    before = next(a for a in ha.areas if a["aliases"][0] == "living")

    def rename(d):
        living = next(a for a in d["areas"] if a["id"] == "living")
        living["id"] = "living_room"
        living["aliases"] = ["living", "salon"]
        for t in d["things"]:
            if t["area"] == "living":
                t["area"] = "living_room"
            t["bind"] = ["living_room" if b == "living" else b for b in t.get("bind", [])]
        for m in d["assist"].get("mics", []):  # what asks from the room follows it (0.34)
            if m["room"] == "living":
                m["room"] = "living_room"

    path = house_with(rename)
    room = path.parent / "rooms" / "living.yml"
    room.write_text(
        room.read_text()
        .replace("id: living\n", "id: living_room\n")
        .replace("aliases: [salon", "aliases: [living, salon")
    )
    story = path.parent / "scenarios" / "wakeup.yml"
    story.write_text(
        story.read_text()
        .replace("living/", "living_room/")
        .replace("light.living_", "light.living_room_")
    )
    house = load_house(path)
    steps = apply(house, secrets, tmp_path, ha, check=False)
    st = states(steps)
    assert st["area living_room"] == "changed"
    after = next(a for a in ha.areas if a["area_id"] == before["area_id"])
    assert after["aliases"] == ["living_room", "living", "salon", "le salon"]
    assert len([a for a in ha.areas if a["name"] == "Salon"]) == 1
    assert "area (salon)" not in st


def test_the_token_lost_on_disk_is_minted_again_by_password(witness, secrets, tmp_path):
    ha = FakeHA()
    apply(witness, secrets, tmp_path, ha, check=False)
    (tmp_path / ".regie/tokens/regie").unlink()
    before = len(ha.llat)
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    assert "POST /auth/login_flow" in ha.log
    assert states(steps)["token regie"] == "changed"
    assert len(ha.llat) == before  # the stale one deleted, a new one minted
    assert (tmp_path / ".regie/tokens/regie").is_file()


def test_a_wrong_owner_password_says_so(witness, secrets, tmp_path):
    ha = FakeHA()
    apply(witness, secrets, tmp_path, ha, check=False)
    (tmp_path / ".regie/tokens/regie").unlink()
    with pytest.raises(HouseError, match="owner_password"):
        apply(witness, {**secrets, "owner_password": "nope"}, tmp_path, ha, check=False)


def test_check_on_a_fresh_brain_stops_at_the_owner(witness, secrets, tmp_path):
    ha = FakeHA()
    steps = apply(witness, secrets, tmp_path, ha, check=True)
    assert [s.state for s in steps] == ["would"] and not ha.users
    assert summary(steps, True) == "apply: 1 would change, 0 ok"


def test_check_on_a_furnished_brain_plans_a_relabel(witness, secrets, tmp_path, house_with):
    ha = FakeHA()
    apply(witness, secrets, tmp_path, ha, check=False)

    def rename(d):
        d["areas"][0]["label"] = "Vestibule"

    house = load_house(house_with(rename))
    steps = apply(house, secrets, tmp_path, ha, check=True)
    st = states(steps)
    assert st["area hall"] == "would" and ha.areas[0]["name"] == "Entrée"
    steps = apply(house, secrets, tmp_path, ha, check=False)
    assert states(steps)["area hall"] == "changed" and ha.areas[0]["name"] == "Vestibule"


def test_a_form_the_house_cannot_answer_is_a_fault(witness, secrets, tmp_path):
    ha = FakeHA()
    apply(witness, secrets, tmp_path, ha, check=False)
    ha.token = next(t for t, k in ha.tokens.items() if k == "llat")
    with pytest.raises(HouseError, match="asks"):
        walk(ha, "mqtt", {"nothing": 1})
    assert not ha.flows  # closed behind it


def test_missing_secrets_are_named(witness, tmp_path):
    with pytest.raises(HouseError, match="owner_password"):
        apply(witness, {}, tmp_path, FakeHA(), check=False)


def test_home_assistants_own_first_areas_are_adopted_by_name(witness, secrets, tmp_path):
    ha = FakeHA()
    # what a French first boot leaves behind: three areas, no alias
    for name in ("Salon", "Cuisine", "Chambre"):
        ha.areas.append({"area_id": name.lower(), "name": name, "aliases": [], "floor_id": None})
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    st = states(steps)
    assert st["area living"] == "changed"
    living = next(a for a in ha.areas if a["area_id"] == "salon")
    assert living["aliases"] == ["living", "salon", "le salon"] and living["name"] == "Salon"
    assert living["floor_id"] == ha.floors[0]["floor_id"]
    assert [a for a in ha.areas if a["name"] == "Salon"] == [living]  # adopted, not duplicated
    assert st["area kitchen"] == "changed"  # Cuisine adopted by the witness's kitchen too
    assert (
        st["area (chambre)"] == "ok" and "area (cuisine)" not in st
    )  # Chambre reported, left alone
    again = apply(witness, secrets, tmp_path, ha, check=False)
    assert set(states(again).values()) == {"ok", "hand", "waiting"}  # + the mesh, absent here


def test_a_trial_that_fails_at_the_door_is_not_promoted(witness, secrets, tmp_path, monkeypatch):
    ha = FakeHA()
    monkeypatch.setattr("regie.apply.probe", lambda url, via=None: 400)
    with pytest.raises(HouseError, match="answers 400"):
        apply(witness, secrets, tmp_path, ha, check=False)
    assert ha.http["pending"] is not None and ha.http["stable"]["trusted_proxies"] == []


def test_a_pending_trial_left_running_is_promoted_on_the_next_run(witness, secrets, tmp_path):
    ha = FakeHA()
    ha.http["pending"] = {
        **ha.http["default"],
        "use_x_forwarded_for": True,
        "trusted_proxies": ["192.0.2.2/32"],
    }
    ha.http["active"] = "pending"
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    assert states(steps)["http"] == "changed" and ha.restarts == 0
    assert ha.http["stable"]["trusted_proxies"] == ["192.0.2.2/32"]


def test_a_failed_pending_is_ignored_and_a_fresh_trial_configured(witness, secrets, tmp_path):
    ha = FakeHA()
    ha.http["pending"] = {
        **ha.http["default"],
        "use_x_forwarded_for": True,
        "trusted_proxies": ["192.0.2.2"],
        "error": "not_promoted",
    }
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    assert states(steps)["http"] == "changed" and ha.restarts == 1 and ha.http["pending"] is None


def test_the_door_is_proven_through_the_proxy(witness, secrets, tmp_path, monkeypatch):
    seen = {}
    monkeypatch.setattr(
        "regie.apply.probe", lambda url, via=None: seen.update(url=url, via=via) or 200
    )
    apply(witness, secrets, tmp_path, FakeHA(), check=False)
    assert seen == {"url": "https://home.example.com/manifest.json", "via": "192.0.2.2"}


def test_probe_speaks_http_through_a_given_address(monkeypatch):
    import socket as _socket

    sent = {}

    class FakeSock:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def sendall(self, data):
            sent["req"] = data.decode()

        def recv(self, n):
            return b"HTTP/1.1 200 OK\r\nContent-Type: x\r\n\r\n"

    monkeypatch.setattr(
        _socket,
        "create_connection",
        lambda addr, timeout=None: sent.update(addr=addr) or FakeSock(),
    )
    assert real_probe("http://door.example.com/manifest.json", via="192.0.2.2") == 200
    assert sent["addr"] == ("192.0.2.2", 80) and "Host: door.example.com" in sent["req"]


# --- the things' integrations (0.3) --------------------------------------------


def test_check_plans_the_entries_without_starting_a_flow(witness, secrets, tmp_path):
    ha = FakeHA()
    apply(witness, secrets, tmp_path, ha, check=False)
    ha.entries = {"mqtt": ha.entries["mqtt"]}  # the things' entries gone (a rebuilt brain)
    seen = len(ha.log)
    steps = apply(witness, secrets, tmp_path, ha, check=True)
    st = states(steps)
    assert st["entry kitchen_printer"] == "would"
    assert st["entry living_tv (androidtv_remote)"] == "hand"
    assert st["entry living_tv (cast)"] == "would"
    printer = next(s for s in steps if s.name == "entry kitchen_printer")
    assert printer.detail == "set up ipp at 192.0.2.32"
    assert not ha.flows and ha.pin_shown == 0 and "POST " + FLOWS not in ha.log[seen:]
    # 8 entries wanted + the Matter server's + the border router's + the LLM's
    # entry and its agent (assist, 0.31) + the ears' and the mouth's wyoming
    # entries (0.34), 1 by hand
    assert summary(steps, True).startswith("apply: 13 would change")


def test_a_thing_that_does_not_answer_is_waiting_not_a_fault(witness, secrets, tmp_path):
    ha = FakeHA()
    ha.off.add("192.0.2.32")  # the printer is off (or not at its reserved address yet)
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    printer = next(s for s in steps if s.name == "entry kitchen_printer")
    assert printer.state == "waiting" and "192.0.2.32 does not answer" in printer.detail
    assert "ipp" not in ha.entries and not ha.flows  # nothing made, nothing left open
    # the printer, the mesh no test answers for, the LLM's agent (no server in a
    # test), the pipeline (no porter before the restart) and the phone's mic
    # (no device registered in a bare fake, 0.34)
    assert ", 5 waiting" in summary(steps, False)
    ha.off.clear()  # powered on: the next apply makes the entry
    again = apply(witness, secrets, tmp_path, ha, check=False)
    assert states(again)["entry kitchen_printer"] == "changed"


def test_a_pin_is_a_hand_for_apply_and_typed_by_link(witness, secrets, tmp_path):
    ha = FakeHA()
    apply(witness, secrets, tmp_path, ha, check=False)
    assert ha.pin_shown == 0
    asked = []

    def prompt(field, flow):
        asked.append(field)
        return "0000" if len(asked) == 1 else "1234"  # a typo first, then the right one

    out = link(
        witness,
        {},
        tmp_path,
        ha,
        "living_tv",
        prompt=prompt,
        on_url=lambda url: None,
        wait_external=lambda fid: True,
    )
    assert out.state == "changed" and asked == ["pin", "pin"] and ha.pin_shown == 1
    assert entry_titles(ha, "androidtv_remote") == ["TV"]
    assert ha.entries["androidtv_remote"][0]["_data"]["host"] == "192.0.2.20"
    assert out.detail.startswith("androidtv_remote: set up")  # cast was in already: skipped
    again = apply(witness, secrets, tmp_path, ha, check=False)
    assert states(again)["entry living_tv (androidtv_remote)"] == "ok"
    assert (
        link(
            witness,
            {},
            tmp_path,
            ha,
            "living_tv",
            prompt=prompt,
            on_url=lambda url: None,
            wait_external=lambda fid: True,
        ).state
        == "ok"
    )  # nothing left to link


def test_a_consent_needs_credentials_then_a_browser(with_oven, secrets, tmp_path):
    ha = FakeHA()
    steps = apply(with_oven, secrets, tmp_path, ha, check=False)
    st = states(steps)
    assert "credentials home_connect" not in st  # no secret, no credential: nothing to say
    oven = next(s for s in steps if s.name == "entry kitchen_oven")
    assert oven.state == "hand" and oven.detail == (
        "home_connect: a consent in a browser — regie link kitchen_oven "
        "[cloud_push: its control needs the internet]"
    )
    assert st["entry living_receiver"] == "changed" and entry_titles(ha, "heos") == ["HEOS System"]
    # link without credentials: the brain says what it lacks
    out = link(
        with_oven,
        {},
        tmp_path,
        ha,
        "kitchen_oven",
        prompt=lambda f, fl: "",
        on_url=lambda u: None,
        wait_external=lambda fid: True,
    )
    assert out.state == "hand" and "home_connect_client_id" in out.detail and not ha.flows
    # the secrets carry the credentials: apply creates them, link walks the consent
    with_creds = {**secrets, "home_connect_client_id": "id-1", "home_connect_client_secret": "s-1"}
    steps = apply(with_oven, with_creds, tmp_path, ha, check=False)
    assert states(steps)["credentials home_connect"] == "changed"
    assert [(c["domain"], c["client_id"], c["name"]) for c in ha.credentials] == [
        ("home_connect", "id-1", "regie")
    ]
    seen = {}

    def on_url(url):
        seen["url"] = url
        ha.consent(
            re.search(r"state=(\w+)", url).group(1)
        )  # the person consents, the callback lands

    out = link(
        with_oven,
        with_creds,
        tmp_path,
        ha,
        "kitchen_oven",
        prompt=lambda f, fl: "",
        on_url=on_url,
        wait_external=lambda fid: any(True for _ in FakeWs(ha).events(0, 1)),
    )
    assert out.state == "changed" and seen["url"].startswith("https://vendor.example/authorize")
    assert entry_titles(ha, "home_connect") == ["regie"] and not ha.flows
    again = apply(with_oven, with_creds, tmp_path, ha, check=False)
    st = states(again)
    assert st["credentials home_connect"] == "ok" and st["entry kitchen_oven"] == "ok"
    assert len(ha.credentials) == 1


def test_a_consent_that_never_comes_closes_the_flow(with_oven, secrets, tmp_path):
    ha = FakeHA()
    apply(with_oven, secrets, tmp_path, ha, check=False)
    ha.token = next(t for t, k in ha.tokens.items() if k == "llat")
    # smartthings consents through a cloud link: no credentials needed, a browser is
    with pytest.raises(HouseError, match="no consent"):
        walk(ha, "smartthings", {}, on_url=lambda u: None, wait_external=lambda fid: False)
    assert not ha.flows


def test_a_discovered_flow_of_a_listed_thing_is_continued(witness, secrets, tmp_path):
    ha = FakeHA()
    apply(witness, secrets, tmp_path, ha, check=False)
    del ha.entries["ipp"]
    fid = ha.discover("ipp", "urn:uuid:printer-1", "EPSON XP")  # zeroconf saw the printer
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    printer = next(s for s in steps if s.name == "entry kitchen_printer")
    assert printer.state == "changed" and entry_titles(ha, "ipp") == ["EPSON XP"]
    assert f"GET {FLOWS}/{fid}" in ha.log and not ha.progress  # continued, not started anew


def test_a_discovered_flow_that_may_not_be_this_row_is_left_alone(
    witness, secrets, tmp_path, house_with
):
    def two_printers(d):
        d["things"].append(
            {
                "id": "hall_printer",
                "area": "hall",
                "kind": "printer",
                "via": "wifi",
                "host": "192.0.2.34",
                "integration": "ipp",
            }
        )

    house = load_house(house_with(two_printers))
    ha = FakeHA()
    fid = ha.discover("ipp", "urn:uuid:printer-1", "EPSON XP")
    steps = apply(house, secrets, tmp_path, ha, check=False)
    st = states(steps)
    assert st["entry kitchen_printer"] == st["entry hall_printer"] == "changed"
    assert sorted(entry_titles(ha, "ipp")) == ["192.0.2.32", "192.0.2.34"]
    assert fid in ha.flows  # two rows, one discovered flow: whose? the UI's to say


def test_a_discovered_thing_no_row_names_is_a_line_not_a_tile(witness, secrets, tmp_path):
    ha = FakeHA()
    fid = ha.discover("denonavr", "Denon X-1", "Denon X")
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    line = next(s for s in steps if s.name == "discovered (denonavr)")
    assert (
        line.state == "ok" and line.detail == "Denon X-1 (zeroconf) — not in home.yml, left alone"
    )
    assert fid in ha.flows and "denonavr" not in ha.entries  # left to the UI, or to a row


def test_a_discovered_tv_is_the_rows_by_its_mac(witness, secrets, tmp_path):
    ha = FakeHA()
    apply(witness, secrets, tmp_path, ha, check=False)
    fid = ha.discover("androidtv_remote", "00:00:5e:00:53:20", "TV")
    out = link(
        witness,
        {},
        tmp_path,
        ha,
        "living_tv",
        prompt=lambda f, fl: "1234",
        on_url=lambda u: None,
        wait_external=lambda fid: True,
    )
    assert out.state == "changed" and f"GET {FLOWS}/{fid}" in ha.log
    assert entry_titles(ha, "androidtv_remote") == ["TV"]


def test_the_conductor_names_the_door_on_every_request(witness, monkeypatch):
    """Without `my`, Home Assistant builds the OAuth callback from the header the
    frontend sends (HA-Frontend-Base): the client sends the house's url."""
    import io
    import urllib.request

    from regie.apply import Conductor

    seen = {}

    class Reply(io.BytesIO):
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake_urlopen(req, timeout=None):
        seen.update(req.headers)
        return Reply(b"{}")

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    ha = HomeAssistant("http://127.0.0.1:8123", token="t")
    Conductor(witness, {}, "/tmp/x", ha)
    ha.post(FLOWS, {"handler": "home_connect"})
    assert seen.get("Ha-frontend-base") == "https://home.example.com"


# --- the Matter pack: the server's entry, a device's room, the walk's Matter half ---


def test_the_matter_server_gets_its_entry_and_a_keyed_device_its_room(witness, secrets, tmp_path):
    ha = FakeHA()
    bulb = ha.matter_node("EX-000001", "00:00:5e:00:53:41")  # commissioned by the phone
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    st = states(steps)
    assert st["entry matter"] == "changed"
    assert ha.entries["matter"][0]["_data"] == {"url": "ws://localhost:5580/ws"}
    # the bulb's row (living_bulb, serial EX-000001): roomed, named, its light renamed
    assert st["device living_bulb"] == "changed"
    living = next(a for a in ha.areas if a["aliases"][0] == "living")
    assert bulb["area_id"] == living["area_id"] and bulb["name_by_user"] == "living_bulb"
    assert "light.living_bulb" in {e["entity_id"] for e in ha.entities}
    assert "update.bulb_a19_" in "".join(e["entity_id"] for e in ha.entities)  # untouched
    again = states(apply(witness, secrets, tmp_path, ha, check=False))
    assert again["entry matter"] == "ok" and again["device living_bulb"] == "ok"
    assert len(ha.entries["matter"]) == 1


def test_a_things_other_entities_wear_its_name_too(witness, secrets, tmp_path):
    """0.17: every entity of a thing's device is <domain>.<id>_<what> — a
    Matter switch by its endpoint (the number a gesture profile speaks), the
    rest by its own name; a disabled one and a nameless one are left alone."""
    ha = FakeHA()
    bulb = ha.matter_node("EX-000001", "00:00:5e:00:53:41")

    def more(entity_id, name, uid, disabled=None):
        ha.entities.append(
            {
                "entity_id": entity_id,
                "device_id": bulb["id"],
                "platform": "matter",
                "entity_category": None,
                "disabled_by": disabled,
                "original_name": name,
                "unique_id": uid,
            }
        )

    more(
        "sensor.bulb_a19_1_illuminance", "Illuminance", "FF-1-MatterNodeDevice-1-LightSensor-1024-"
    )
    more("event.bulb_a19_1_button_3", "Button (3)", "FF-1-MatterNodeDevice-3-GenericSwitch-59-")
    more(
        "button.bulb_a19_1_identify_2", "Identify (2)", "FF-1-MatterNodeDevice-2-IdentifyButton-3-"
    )
    more("sensor.bulb_a19_1_uptime", "Uptime", "FF-1-MatterNodeDevice-0-GeneralDiag", "integration")
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    assert states(steps)["device living_bulb"] == "changed"
    ids = {e["entity_id"] for e in ha.entities}
    assert {
        "light.living_bulb",
        "sensor.living_bulb_illuminance",
        "event.living_bulb_3",
        "button.living_bulb_identify_2",
    } <= ids
    assert "sensor.bulb_a19_1_uptime" in ids, "disabled: left"
    assert "update.bulb_a19_1_firmware" in ids, "no name of its own: left"
    again = states(apply(witness, secrets, tmp_path, ha, check=False))
    assert again["device living_bulb"] == "ok"


def test_a_box_that_is_two_devices_is_roomed_twice_and_renamed_never(witness, secrets, tmp_path):
    ha = FakeHA()
    tv_cast = ha.network_device("00:00:5e:00:53:20", "TV cast", platform="cast")
    tv_remote = ha.network_device("00:00:5e:00:53:20", "TV remote", platform="androidtv_remote")
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    st = states(steps)
    assert st["device living_tv (TV cast)"] == "changed"
    assert st["device living_tv (TV remote)"] == "changed"
    living = next(a for a in ha.areas if a["aliases"][0] == "living")
    assert tv_cast["area_id"] == living["area_id"] and tv_remote["area_id"] == living["area_id"]
    assert tv_cast["name_by_user"] == "living_tv" and tv_remote["name_by_user"] == "living_tv"
    ids = {e["entity_id"] for e in ha.entities}
    assert "media_player.living_tv" not in ids  # two players for one box keep their own numbering


def test_a_device_not_there_yet_is_skipped_in_silence(witness, secrets, tmp_path):
    ha = FakeHA()
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    assert "device living_bulb" not in states(steps)


def test_a_device_with_no_address_is_keyed_on_an_identifier(secrets, tmp_path, house_with):
    """A cast speaker gives the registry no MAC and no serial_number - its
    identifier value (the cast UUID) is the serial its row keys on (0.6.2)."""
    ha = FakeHA()
    speaker = ha.network_device("", "Mi Smart Speaker", platform="cast")
    ident = speaker["identifiers"][0][1]
    home = house_with(
        lambda d: d["things"].append(
            {
                "id": "hall_speaker",
                "area": "hall",
                "kind": "speaker",
                "via": "wifi",
                "label": "Enceinte",
                "integration": "cast",
                "serial": ident,
            }
        )
    )
    steps = apply(load_house(home), secrets, tmp_path, ha, check=False)
    st = states(steps)
    assert st["device hall_speaker"] == "changed"
    hall = next(a for a in ha.areas if a["aliases"][0] == "hall")
    assert speaker["area_id"] == hall["area_id"] and speaker["name_by_user"] == "Enceinte"
    assert "media_player.hall_speaker" in {e["entity_id"] for e in ha.entities}


def test_a_zigbee_thing_is_keyed_on_its_radio_address_and_its_light_renamed(
    witness, secrets, tmp_path
):
    """The defect this fixes: a Zigbee row carries neither serial nor mac, so
    it never reached this step at all — and Home Assistant had minted its
    entity id at the interview, from the radio address. Every scene, default
    and effect in the house aims at `light.<id>`: unless the entity wears
    that name, a look reaches no bulb."""
    ha = FakeHA()
    ceiling = ha.bridge_device("0x000d6ffffe000001")
    lamp = ha.bridge_device("0x000d6ffffe000002")
    st = states(apply(witness, secrets, tmp_path, ha, check=False))
    assert st["device living_ceiling"] == "changed"
    assert st["device living_floor_lamp"] == "changed"
    living = next(a for a in ha.areas if a["aliases"][0] == "living")
    assert ceiling["area_id"] == living["area_id"] and ceiling["name_by_user"] == "living_ceiling"
    assert lamp["area_id"] == living["area_id"] and lamp["name_by_user"] == "Lampadaire"
    ids = {e["entity_id"] for e in ha.entities}
    assert {"light.living_ceiling", "light.living_floor_lamp"} <= ids
    assert not any(e.startswith("light.0x") for e in ids)
    assert "sensor.0x000d6ffffe000001_linkquality" in ids  # a diagnostic is not the thing
    again = states(apply(witness, secrets, tmp_path, ha, check=False))
    assert again["device living_ceiling"] == "ok" and again["device living_floor_lamp"] == "ok"


def test_a_zigbee_device_the_bridge_names_without_its_prefix_still_matches(
    witness, secrets, tmp_path
):
    """The prefix is the instance's, not the protocol's — one radio per
    instance, and a bridge may publish the address alone."""
    ha = FakeHA()
    ceiling = ha.bridge_device("0x000d6ffffe000001", prefix="")
    ceiling["identifiers"] = [["mqtt", "0x000d6ffffe000001"]]
    st = states(apply(witness, secrets, tmp_path, ha, check=False))
    assert st["device living_ceiling"] == "changed"
    assert "light.living_ceiling" in {e["entity_id"] for e in ha.entities}


def test_a_zigbee_device_that_is_two_lights_is_roomed_and_renamed_never(witness, secrets, tmp_path):
    """Two lights under one radio address: which one is the row? Neither —
    the room and the name still land, the entity ids stay the bridge's."""
    ha = FakeHA()
    dev = ha.bridge_device("0x000d6ffffe000001")
    ha.entities.append(
        {
            "entity_id": "light.0x000d6ffffe000001_2",
            "device_id": dev["id"],
            "platform": "mqtt",
            "entity_category": None,
            "disabled_by": None,
        }
    )
    st = states(apply(witness, secrets, tmp_path, ha, check=False))
    assert st["device living_ceiling"] == "changed"
    living = next(a for a in ha.areas if a["aliases"][0] == "living")
    assert dev["area_id"] == living["area_id"]
    assert "light.living_ceiling" not in {e["entity_id"] for e in ha.entities}


def test_check_plans_the_zigbee_rename_and_touches_nothing(witness, secrets, tmp_path):
    ha = FakeHA()
    apply(witness, secrets, tmp_path, ha, check=False)  # furnished
    ceiling = ha.bridge_device("0x000d6ffffe000001")
    steps = apply(witness, secrets, tmp_path, ha, check=True)
    step = next(s for s in steps if s.name == "device living_ceiling")
    assert step.state == "would" and "light.living_ceiling" in step.detail
    assert ceiling["area_id"] is None
    assert "light.0x000d6ffffe000001" in {e["entity_id"] for e in ha.entities}


def test_check_plans_the_room_and_touches_nothing(witness, secrets, tmp_path):
    ha = FakeHA()
    apply(witness, secrets, tmp_path, ha, check=False)  # furnished
    bulb = ha.matter_node("EX-000001", "00:00:5e:00:53:41")
    steps = apply(witness, secrets, tmp_path, ha, check=True)
    st = states(steps)
    assert st["device living_bulb"] == "would"
    assert bulb["area_id"] is None and bulb["name_by_user"] is None
    assert "light.living_bulb" not in {e["entity_id"] for e in ha.entities}


def test_a_server_that_does_not_answer_is_waiting_not_a_fault(witness, secrets, tmp_path):
    ha = FakeHA()
    ha.matter_down = True
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    entry = next(s for s in steps if s.name == "entry matter")
    assert entry.state == "waiting" and "matter-server.service up?" in entry.detail
    assert not ha.entries.get("matter") and not ha.flows


def test_pair_matter_adopts_the_fresh_node_into_a_row(witness, secrets, tmp_path):
    ha = FakeHA()
    apply(witness, secrets, tmp_path, ha, check=False)
    ha.matter_node("EX-000001", "00:00:5e:00:53:41")  # the witness's row already
    ha.matter_node(
        "EX-000002", "00:00:5e:00:53:42", model="Bulb E14"
    )  # the phone just did this one
    row = pair_matter(
        witness, secrets, tmp_path, ha, room="hall", role="main", at=None, code=None, serial=None
    )
    found = row.pop("_found")
    assert row == {
        "id": "hall_main_2",  # hall_ceiling fills main already; light.hall_main is the group
        "area": "hall",
        "kind": "light",
        "via": "matter",
        "vendor": "Example",
        "model": "Bulb E14",
        "serial": "EX-000002",
        "mac": "00:00:5e:00:53:42",
        "role": "main",
    }
    assert found["device"] == "Bulb E14"
    assert len(found["entities"]) == 1 and found["entities"][0].startswith("light.bulb_e14_")


def test_pair_matter_by_code_commissions_over_ip_first(witness, secrets, tmp_path):
    ha = FakeHA()
    apply(witness, secrets, tmp_path, ha, check=False)
    ha.commissionable["34970112332"] = {"serial": "EX-000009", "mac": "00:00:5e:00:53:49"}
    row = pair_matter(witness, secrets, tmp_path, ha, room="hall", code="34970112332")
    assert ha.commissioned == ["34970112332"]
    # hall_ceiling is the hall's first light: the generated id counts from it
    assert row["id"] == "hall_light_2" and row["serial"] == "EX-000009"


def test_pair_matter_says_when_nothing_or_too_much_is_fresh(witness, secrets, tmp_path):
    ha = FakeHA()
    apply(witness, secrets, tmp_path, ha, check=False)
    with pytest.raises(HouseError, match="no Matter device the house does not already name"):
        pair_matter(witness, secrets, tmp_path, ha, room="hall")
    ha.matter_node("EX-000002", "00:00:5e:00:53:42")
    ha.matter_node("EX-000003", "00:00:5e:00:53:43")
    with pytest.raises(HouseError, match="2 Matter devices the house does not name") as exc:
        pair_matter(witness, secrets, tmp_path, ha, room="hall")
    assert "serial 'EX-000003'" in str(exc.value)
    row = pair_matter(witness, secrets, tmp_path, ha, room="hall", serial="EX-000003")
    assert row["serial"] == "EX-000003"
    with pytest.raises(HouseError, match="no such area"):
        pair_matter(witness, secrets, tmp_path, ha, room="attic")
    with pytest.raises(HouseError, match="--at needs a --role"):
        pair_matter(witness, secrets, tmp_path, ha, room="hall", at="left")


def test_a_device_with_no_address_is_the_one_under_the_rows_entry(witness, secrets, tmp_path):
    ha = FakeHA()
    apply(witness, secrets, tmp_path, ha, check=False)  # the printer's ipp entry made
    ipp = ha.entries["ipp"][0]
    printer = ha.network_device(None, "ET-4750", domains=("sensor",), platform="ipp", entry=ipp)
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    assert states(steps)["device kitchen_printer"] == "changed"
    kitchen = next(a for a in ha.areas if a["aliases"][0] == "kitchen")
    assert printer["area_id"] == kitchen["area_id"]
    assert printer["name_by_user"] == "kitchen_printer"
    # a printer has no entity of its own (0.32): the device is roomed and named,
    # its sensors wear the thing's name as the OTHER entities of a device do,
    # and none is renamed to `sensor.kitchen_printer` — no tile names it
    ids = {e["entity_id"] for e in ha.entities if e.get("device_id") == printer["id"]}
    assert ids and "sensor.kitchen_printer" not in ids
    assert all(i.startswith("sensor.") for i in ids)


def test_an_entry_holding_two_devices_names_no_row(witness, secrets, tmp_path):
    ha = FakeHA()
    apply(witness, secrets, tmp_path, ha, check=False)
    cast = ha.entries["cast"][0]  # one entry for every cast on the lane
    a = ha.network_device(None, "Puck A", platform="cast", entry=cast)
    b = ha.network_device(None, "Puck B", platform="cast", entry=cast)
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    assert "device living_cast" not in states(steps)
    assert a["area_id"] is None and b["area_id"] is None


def test_a_node_without_a_serial_is_keyed_on_its_address(witness, secrets, tmp_path, house_with):
    """A Govee bulb reports no serial number: the walk keys its row on the
    hardware address the node's diagnostics report; apply finds it by that."""
    ha = FakeHA()
    apply(witness, secrets, tmp_path, ha, check=False)
    ha.matter_node("EX-000001", "00:00:5e:00:53:41")  # the witness's own row
    bulb = ha.matter_node(None, "00:00:5e:00:53:52", model="Bulb")
    row = pair_matter(witness, secrets, tmp_path, ha, room="hall", role="lamp", only_fabric=True)
    found = row.pop("_found")
    assert "serial" not in row and row["mac"] == "00:00:5e:00:53:52"
    assert row["id"] == "hall_lamp_1"  # light.hall_lamp is the role's group, never a bulb's
    assert found["evicted"] == ["Google LLC (fabric 1)"] and bulb["_fabrics"] == [
        (2, "Test Vendor")
    ]

    house = load_house(
        house_with(lambda d: d["things"].append(row))
    )  # the row, where the house keeps them
    steps = apply(house, secrets, tmp_path, ha, check=False)
    assert states(steps)["device hall_lamp_1"] == "changed"
    hall = next(a for a in ha.areas if a["aliases"][0] == "hall")
    assert bulb["area_id"] == hall["area_id"] and bulb["name_by_user"] == "hall_lamp_1"
    assert "light.hall_lamp_1" in {e["entity_id"] for e in ha.entities}
    # a second walk: the bulb is named now, nothing is fresh
    with pytest.raises(HouseError, match="no Matter device the house does not already name"):
        pair_matter(house, secrets, tmp_path, ha, room="hall")
    # and --serial takes an address too
    ha.matter_node(None, "00:00:5e:00:53:53", model="Bulb")
    assert (
        pair_matter(house, secrets, tmp_path, ha, room="hall", serial="00:00:5E:00:53:53")["mac"]
        == "00:00:5e:00:53:53"
    )


def test_other_fabrics_are_reported_and_kept_unless_asked(witness, secrets, tmp_path):
    ha = FakeHA()
    apply(witness, secrets, tmp_path, ha, check=False)
    ha.matter_node("EX-000001", "00:00:5e:00:53:41")
    bulb = ha.matter_node("EX-000002", "00:00:5e:00:53:42")
    row = pair_matter(witness, secrets, tmp_path, ha, room="hall")
    assert row["_found"]["other_fabrics"] == ["Google LLC (fabric 1)"]
    assert not row["_found"]["evicted"] and len(bulb["_fabrics"]) == 2


def test_the_house_policy_evicts_other_fabrics_at_every_apply(secrets, tmp_path, house_with):
    def policy(d):
        d["matter"] = {"only_fabric": True}

    house = load_house(house_with(policy))
    ha = FakeHA()
    apply(house, secrets, tmp_path, ha, check=False)
    bulb = ha.matter_node("EX-000001", "00:00:5e:00:53:41")  # the witness's living_bulb
    steps = apply(house, secrets, tmp_path, ha, check=True)
    evict = [s for s in steps if s.name == "device living_bulb" and "evict" in s.detail]
    assert evict and evict[0].state == "would" and len(bulb["_fabrics"]) == 2
    steps = apply(house, secrets, tmp_path, ha, check=False)
    evict = [s for s in steps if s.name == "device living_bulb" and "evict" in s.detail]
    assert evict[0].detail == "evict Google LLC (fabric 1) — the brain's fabric only"
    assert bulb["_fabrics"] == [(2, "Test Vendor")]
    again = apply(house, secrets, tmp_path, ha, check=False)
    assert not [s for s in again if "evict" in s.detail]  # nothing left to evict
    assert states(again)["device living_bulb"] == "ok"


def test_the_rooms_get_their_icons_and_the_groups_are_hidden(secrets, tmp_path, house_with):
    def icons(d):
        for a in d["areas"]:
            if a["id"] == "living":
                a["icon"] = "mdi:sofa"

    house = load_house(house_with(icons))
    ha = FakeHA()
    # the group entities the packages render, as HA registers them at start
    for g in ("light.living_lights", "light.living_main", "light.living_lamp"):
        ha.entities.append(
            {"entity_id": g, "device_id": None, "platform": "group", "hidden_by": None}
        )
    steps = apply(house, secrets, tmp_path, ha, check=False)
    living = next(a for a in ha.areas if a["aliases"][0] == "living")
    assert living.get("icon") == "mdi:sofa"
    st = [s for s in steps if s.name == "plumbing"]
    assert {s.detail.split()[1] for s in st} == {
        "light.living_lights",
        "light.living_main",
        "light.living_lamp",
    }
    assert all(e.get("hidden_by") == "user" for e in ha.entities if e.get("platform") == "group")
    again = apply(house, secrets, tmp_path, ha, check=False)
    assert not [s for s in again if s.name == "plumbing"]  # hidden already


def test_pair_ends_a_light_in_a_known_state(witness, secrets, tmp_path):
    ha = FakeHA()
    apply(witness, secrets, tmp_path, ha, check=False)
    ha.matter_node("EX-000001", "00:00:5e:00:53:41")
    ha.matter_node("EX-000002", "00:00:5e:00:53:42")
    pair_matter(witness, secrets, tmp_path, ha, room="hall", role="main")
    on = [x for x in ha.log if x == "POST /api/services/light/turn_on"]
    off = [x for x in ha.log if x == "POST /api/services/light/turn_off"]
    assert on and off, "the adoption blink: on bright, a breath, off - the state agrees after"


# --- the plan's card as a lovelace resource (0.13.2) --------------------------------
def test_the_plan_card_is_a_lovelace_resource_registered_once(witness, secrets, tmp_path):
    """Read live on 2026-09-03: imported through extra_module_url the card raced
    Home Assistant's app and lost its element to the scoped-registry polyfill.
    A resource loads after the app. The conductor registers exactly one, keyed
    on the file, rewrites it when the version in the URL moves, and never
    registers it twice."""
    from regie.floorplan import CARD_URL

    ha = FakeHA()
    from regie import __version__

    steps = apply(witness, secrets, tmp_path, ha, check=False)
    assert states(steps)["resource plan"] == "changed"
    # the plan's card, and the product's own window on the palettes (0.25)
    assert [r["url"] for r in ha.resources] == [
        CARD_URL,
        f"/local/regie-atelier.js?v={__version__}",
    ]
    assert ha.resources[0]["type"] == "module"
    assert states(steps)["resource atelier"] == "changed"
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    assert states(steps)["resource plan"] == "ok" and states(steps)["resource atelier"] == "ok"
    assert len(ha.resources) == 2, "a second run adds nothing"
    # an older version of the card on the brain: the one resource is rewritten
    ha.resources[0]["url"] = "/local/easy-floorplan-card.js?v=0.0.1"
    steps = apply(witness, secrets, tmp_path, ha, check=True)
    assert states(steps)["resource plan"] == "would"
    assert ha.resources[0]["url"].endswith("v=0.0.1"), "check changes nothing"
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    assert states(steps)["resource plan"] == "changed" and ha.resources[0]["url"] == CARD_URL


def test_a_house_without_a_plan_owns_no_card_resource(house_with, secrets, tmp_path):
    import yaml

    home = house_with(lambda d: d["include"].pop("plan"))
    for room in ("living", "hall"):
        f = home.parent / "rooms" / f"{room}.yml"
        data = yaml.safe_load(f.read_text(encoding="utf-8"))
        data.pop("plan")
        f.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    house = load_house(home)
    ha = FakeHA()
    ha.resources.append(
        {"id": "r1", "type": "module", "url": "/local/easy-floorplan-card.js?v=1.0.0"}
    )
    steps = apply(house, secrets, tmp_path, ha, check=False)
    assert states(steps)["resource plan"] == "changed"
    assert [r["url"].split("?")[0] for r in ha.resources] == ["/local/regie-atelier.js"], (
        "a resource for a plan the house does not draw is removed; the palette's stays"
    )
    steps = apply(house, secrets, tmp_path, ha, check=False)
    assert "resource plan" not in states(steps)


# --- the plan's workbench (0.14) ----------------------------------------------------------
def test_the_workbench_is_opened_and_seeded_once(witness, secrets, tmp_path):
    """A storage dashboard for the card's own editor, admins only, seeded with
    the card as the files draw it. A draft holding no plan card at all is
    re-seeded (0.16: nothing of a person's in it to keep)."""
    from regie.plan import WORKBENCH

    ha = FakeHA()
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    assert states(steps)["workbench"] == "changed"
    (d,) = ha.dashboards
    # check mode on a brain that lost it: would, and nothing made
    ha.dashboards.clear()
    steps = apply(witness, secrets, tmp_path, ha, check=True)
    assert states(steps)["workbench"] == "would" and ha.dashboards == []
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    (d,) = ha.dashboards
    assert d["url_path"] == WORKBENCH and d["require_admin"] is True
    cfg = ha.dashboard_configs[WORKBENCH]
    assert cfg["views"][0]["type"] == "panel"
    assert cfg["views"][0]["cards"][0]["type"] == "custom:easy-floorplan-card"
    ha.dashboard_configs[WORKBENCH] = {
        "views": [{"cards": [{"type": "markdown", "content": "a draft"}]}]
    }
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    assert states(steps)["workbench"] == "changed", "no plan card: nothing of a person's to keep"
    assert (
        ha.dashboard_configs[WORKBENCH]["views"][0]["cards"][0]["type"]
        == "custom:easy-floorplan-card"
    )


def test_the_draft_follows_the_files_unless_it_holds_edits(witness, secrets, tmp_path, house_with):
    """THE ONE-WAY SYNC (0.16 - Tom, 2026-09-04: the things the install placed
    were in the room files and NOT in his editor). At every converge the draft
    follows the files - unless it holds edits not yet pulled: then the converge
    says so and keeps the person's work, by hand once the files moved too. A
    Save that re-mints every id and writes floats is not an edit; the memory
    of the last seed is what tells the two apart, and a workbench the conductor
    has no memory of is never overwritten."""
    import copy

    from regie.plan import WORKBENCH, find_card, rewrite, seed_path

    def detail(steps):
        return next(s.detail for s in steps if s.name == "workbench")

    def moved(**points):
        """A copy of the house whose living ceiling holds these points."""
        path = house_with(lambda d: None)
        plan = copy.deepcopy(witness.area("living")["plan"])
        for place, point in points.items():
            plan["at"]["main"][place] = point
        rewrite(path.parent / "rooms" / "living.yml", plan)
        return load_house(path)

    def ceiling():
        card = find_card(ha.dashboard_configs[WORKBENCH])
        return next(i for i in card["floors"][0]["items"] if i["entity"] == "light.living_ceiling")

    ha = FakeHA()
    apply(witness, secrets, tmp_path, ha, check=False)
    assert seed_path(tmp_path).is_file(), "the conductor remembers what it seeded"
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    assert states(steps)["workbench"] == "ok" and "follows the files" in detail(steps)
    # a Save: every id re-minted, haArea set, floats - not an edit
    card = find_card(ha.dashboard_configs[WORKBENCH])
    for f in card["floors"]:
        for n, a in enumerate(f["areas"]):
            a["haArea"], a["id"] = a["id"], f"area_{n}"
            for p in a["points"]:
                p["x"] = float(p["x"]) + 0.2
        for n, it in enumerate(f["items"]):
            it["id"], it["x"] = f"item_{n}", float(it["x"]) - 0.4
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    assert states(steps)["workbench"] == "ok" and ceiling()["id"].startswith("item_")
    # the files move (a converge placed a thing elsewhere): the draft follows
    h2 = moved(front_left=[130, 90])
    steps = apply(h2, secrets, tmp_path, ha, check=True)
    assert states(steps)["workbench"] == "would" and ceiling()["id"].startswith("item_")
    steps = apply(h2, secrets, tmp_path, ha, check=False)
    assert states(steps)["workbench"] == "changed"
    assert "1 thing(s) moved (light.living_ceiling)" in detail(steps)
    assert [ceiling()["x"], ceiling()["y"]] == [130, 90] and ceiling()["id"] == "living_ceiling"
    steps = apply(h2, secrets, tmp_path, ha, check=False)
    assert states(steps)["workbench"] == "ok"
    # a person draws: the draft is kept and the converge says so
    ceiling()["x"] = 180
    steps = apply(h2, secrets, tmp_path, ha, check=False)
    assert states(steps)["workbench"] == "ok"
    assert "edited on the phone (1 thing(s) moved (light.living_ceiling)), kept" in detail(steps)
    assert ceiling()["x"] == 180, "kept"
    # the files move too: by hand, and the draft is still kept
    h3 = moved(front_left=[130, 90], front_right=[300, 95])
    steps = apply(h3, secrets, tmp_path, ha, check=False)
    assert states(steps)["workbench"] == "hand"
    assert "files moved too (1 thing(s) moved (light.living_ceiling_2))" in detail(steps)
    assert ceiling()["x"] == 180, "kept"
    assert "by hand" in summary(steps, False)
    # the pull met them (the files say what the draft says): re-seeded once so
    # the files' own faces reach the editor, then quiet
    h4 = moved(front_left=[180, 90])
    steps = apply(h4, secrets, tmp_path, ha, check=False)
    assert states(steps)["workbench"] == "changed" and "nothing lost" in detail(steps)
    steps = apply(h4, secrets, tmp_path, ha, check=False)
    assert states(steps)["workbench"] == "ok" and "follows the files" in detail(steps)
    # no memory of the seed (a workbench from before 0.16): never overwritten
    seed_path(tmp_path).unlink()
    h5 = moved(front_left=[200, 100])
    steps = apply(h5, secrets, tmp_path, ha, check=False)
    assert states(steps)["workbench"] == "hand" and "no memory" in detail(steps)
    assert ceiling()["x"] == 180, "kept"


def test_an_object_the_house_lost_leaves_no_ghost(witness, secrets, rendered_fresh):
    """0.26.2: a YAML script's registry row is keyed on its object id, so the
    `regie_` rule never saw the four looks Le Passage lost (nor the chip's
    script at 0.26.0); 0.32: a helper's row the same — the old palette's
    thirty-four stores sat in the registry `unavailable · restored` through
    every converge. The manifest remembers what it rendered: an object gone
    from the render that reads unavailable is removed; one still rendered, or
    a person's, is not ours to touch."""
    import json

    from regie.render import MANIFEST

    path = rendered_fresh / MANIFEST
    m = json.loads(path.read_text())
    m["objects_gone"] = ["script.living_fantome", "input_number.house_palette_atelier_start"]
    path.write_text(json.dumps(m))
    ha = FakeHA()
    for entity_id, platform, uid, state in (
        ("script.living_fantome", "script", "living_fantome", "unavailable"),
        ("script.living_today", "script", "living_today", "unavailable"),  # mid-restart
        ("script.mine", "script", "mine", "unavailable"),  # a person's
        (
            "input_number.house_palette_atelier_start",
            "input_number",
            "house_palette_atelier_start",
            "unavailable",
        ),
        (
            "input_number.house_palette_perso1_start",
            "input_number",
            "house_palette_perso1_start",
            "40",
        ),
        ("input_number.mine", "input_number", "mine", "unavailable"),  # a person's
    ):
        ha.entities.append(
            {
                "entity_id": entity_id,
                "device_id": None,
                "platform": platform,
                "entity_category": None,
                "disabled_by": None,
                "unique_id": uid,
            }
        )
        ha.states[entity_id] = state
    steps = apply(witness, secrets, rendered_fresh, ha, check=False)
    orphans = sorted(s.detail for s in steps if s.name == "orphan")
    gone = "removed (the house rendered it once and renders it no more)"
    assert orphans == [
        f"input_number.house_palette_atelier_start {gone}",
        f"script.living_fantome {gone}",
    ]
    ids = {e["entity_id"] for e in ha.entities}
    assert not {"script.living_fantome", "input_number.house_palette_atelier_start"} & ids
    assert {
        "script.living_today",
        "script.mine",
        "input_number.house_palette_perso1_start",
        "input_number.mine",
    } <= ids


def test_a_manifest_of_the_old_shape_still_names_its_ghosts(witness, secrets, rendered_fresh):
    """`apply` on a tree the previous engine rendered (`scripts_gone`, before
    0.32) reads the same memory."""
    import json

    from regie.render import MANIFEST

    path = rendered_fresh / MANIFEST
    m = json.loads(path.read_text())
    path.write_text(json.dumps({"engine": "0.31.0", "files": m["files"], "scripts_gone": ["x"]}))
    ha = FakeHA()
    ha.entities.append(
        {
            "entity_id": "script.x",
            "device_id": None,
            "platform": "script",
            "entity_category": None,
            "disabled_by": None,
            "unique_id": "x",
        }
    )
    ha.states["script.x"] = "unavailable"
    steps = apply(witness, secrets, rendered_fresh, ha, check=False)
    assert [s.detail for s in steps if s.name == "orphan"] == [
        "script.x removed (the house rendered it once and renders it no more)"
    ]


# --- Assist (pack assist, 0.31) ------------------------------------------------------
PLAN_LIGHTS = (
    "light.living_lights",
    "light.living_main",
    "light.living_lamp",
    "light.living_ceiling",
    "light.living_floor_lamp",
    "light.living",
    "script.living_cinema",
    "script.living_evening_drift",
    "switch.zigbee2mqtt_bridge_permit_join",
    "input_select.house_mode",
)


def furnished_for_assist(ha):
    """The brain after the render's restart: the porter's entity is up, the
    lights and looks the plan names exist, Home Assistant's own defaults
    exposed every bulb, the mesh's room group and the permit-join switch."""
    ha.devices.append(
        {
            "id": "dphone",
            "name": "Téléphone témoin",
            "name_by_user": None,
            "area_id": None,
            "identifiers": [["mobile_app", "phone-1"]],
            "config_entries": [],
        }
    )
    ha.entities.append(
        # the row's platform is the component the entity was handed to (0.31.2)
        {
            "entity_id": "conversation.porter",
            "platform": "conversation",
            "unique_id": "regie_porter",
        }
    )
    for eid in PLAN_LIGHTS:
        ha.entities.append({"entity_id": eid, "platform": "group", "unique_id": eid})
    ha.entities[-1 - PLAN_LIGHTS[::-1].index("light.living_lamp")]["aliases"] = ["la lampe"]
    for eid in (
        "light.living_ceiling",
        "light.living_floor_lamp",
        "light.living",
        "light.living_lights",
        "switch.zigbee2mqtt_bridge_permit_join",
    ):
        ha.exposed[eid] = {"conversation": True}


def seen(ha):
    return {e for e, v in ha.exposed.items() if v["conversation"]}


def details(steps):
    return {s.name: s.detail for s in steps}


@pytest.fixture
def models(monkeypatch):
    """The LLM server holds the witness's model (and one more)."""
    held = {"example:9b", "other:1b"}
    monkeypatch.setattr("regie.apply.Conductor.assist_models", lambda self, url: held)
    return held


def test_assist_the_agent_what_it_sees_and_the_pipeline(witness, secrets, tmp_path, models):
    ha = FakeHA()
    furnished_for_assist(ha)
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    st = states(steps)
    assert st["entry ollama"] == "changed" and st["agent ollama"] == "changed"
    (entry,) = ha.entries["ollama"]
    assert entry["_data"] == {"url": "http://192.0.2.50:11434"}
    (agent,) = ha.subentries[entry["entry_id"]]
    assert agent["subentry_type"] == "conversation" and agent["title"] == "Ollama Conversation"
    data = agent["_data"]
    assert data["model"] == "example:9b" and data["llm_hass_api"] == ["assist"]
    assert data["num_ctx"] == 8192 and data["max_history"] == 20
    assert data["keep_alive"] == -1 and data["think"] is False
    # the prompt: Home Assistant's own text, then the house's line
    assert data["prompt"] == HA_PROMPT + "\n\n" + witness.assist()["llm"]["instructions"]
    # what Assist sees: the role groups and the looks in, the bulbs, the mesh's
    # room group, the walk and the permit-join switch out
    assert st["assist exposure"] == "changed"
    assert {
        "light.living_lights",
        "light.living_main",
        "light.living_lamp",
        "script.living_cinema",
        "input_select.house_mode",
    } <= seen(ha)
    assert not seen(ha) & {
        "light.living_ceiling",
        "light.living_floor_lamp",
        "light.living",
        "switch.zigbee2mqtt_bridge_permit_join",
        "script.living_evening_drift",
    }
    # where what it sees belongs: the room's groups and looks in the room's
    # area; a spoken alias on the groups (the role's label, the word for
    # lights) — never a name (customize prints « Le QG — Plafond »); a person's
    # own alias is kept; a look keeps its label
    assert st["assist rooms"] == "changed"
    rows = {e["entity_id"]: e for e in ha.entities}
    living = next(a["area_id"] for a in ha.areas if a["aliases"][0] == "living")
    assert rows["light.living_main"]["area_id"] == living
    assert rows["light.living_main"]["aliases"] == ["Plafond"]
    assert rows["light.living_lamp"]["aliases"] == ["Lampadaire", "la lampe"]
    assert rows["light.living_lights"]["aliases"] == ["Lumières"]
    assert "name" not in rows["light.living_main"]
    assert rows["script.living_cinema"]["area_id"] == living
    assert "aliases" not in rows["script.living_cinema"]
    assert "area_id" not in rows["input_select.house_mode"]
    again = apply(witness, secrets, tmp_path, ha, check=False)
    assert states(again)["assist rooms"] == "ok"
    # the pipeline: the house's, in its language, the porter, prefer local,
    # preferred — Home Assistant's own English one left where it is
    assert st["assist pipeline"] == "changed"
    mine = next(p for p in ha.pipelines if p["name"] == "Maison témoin")
    assert mine["language"] == "fr" and mine["conversation_language"] == "fr"
    assert mine["conversation_engine"] == "conversation.porter"
    assert mine["prefer_local_intents"] is True
    assert mine["stt_engine"] == "stt.faster_whisper" and mine["tts_engine"] == "tts.piper"
    assert ha.preferred == mine["id"]
    assert ha.pipelines[0]["name"] == "Home Assistant" and ha.pipelines[0]["language"] == "en"
    # again: nothing moves, nothing is made twice
    again = states(apply(witness, secrets, tmp_path, ha, check=False))
    for name in ("entry ollama", "agent ollama", "assist exposure", "assist pipeline"):
        assert again[name] == "ok", name
    assert len(ha.entries["ollama"]) == 1 and len(ha.subentries[entry["entry_id"]]) == 1
    assert len(ha.pipelines) == 2


def test_assist_a_changed_line_reconfigures_the_agent_not_the_prompt_twice(
    witness, secrets, tmp_path, models, house_with
):
    ha = FakeHA()
    furnished_for_assist(ha)
    apply(witness, secrets, tmp_path, ha, check=False)

    def breton(d):
        d["assist"]["llm"]["instructions"] = "Réponds en breton."

    house = load_house(house_with(breton))
    st = states(apply(house, secrets, tmp_path, ha, check=False))
    assert st["entry ollama"] == "ok" and st["agent ollama"] == "changed"
    (entry,) = ha.entries["ollama"]
    (agent,) = ha.subentries[entry["entry_id"]]
    assert agent["_data"]["prompt"] == HA_PROMPT + "\n\nRéponds en breton."
    assert states(apply(house, secrets, tmp_path, ha, check=False))["agent ollama"] == "ok"

    # the pipeline's own knobs move the pipeline alone
    def local_off(d):
        d["assist"]["pipeline"] = {"name": "La maison", "prefer_local": False}

    house = load_house(house_with(local_off))
    st = states(apply(house, secrets, tmp_path, ha, check=False))
    assert st["assist pipeline"] == "changed"
    assert [p["name"] for p in ha.pipelines] == ["Home Assistant", "Maison témoin", "La maison"]
    assert ha.preferred == ha.pipelines[2]["id"]


def test_assist_a_sleeping_server_waits_and_so_does_a_missing_model(
    witness, secrets, tmp_path, monkeypatch
):
    ha = FakeHA()
    furnished_for_assist(ha)
    ha.ollama_down = True
    monkeypatch.setattr("regie.apply.Conductor.assist_models", lambda self, url: None)
    st = states(apply(witness, secrets, tmp_path, ha, check=False))
    assert st["entry ollama"] == "waiting" and "agent ollama" not in st
    assert not ha.entries.get("ollama") and not ha.flows
    # the server answers the flow but not the models' door (a race at its wake)
    ha.ollama_down = False
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    assert states(steps)["entry ollama"] == "changed"
    assert states(steps)["agent ollama"] == "waiting"
    assert "does not answer" in details(steps)["agent ollama"]
    # the model is not there: never let Home Assistant download it
    monkeypatch.setattr("regie.apply.Conductor.assist_models", lambda self, url: {"other:1b"})
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    assert states(steps)["agent ollama"] == "waiting"
    assert "not on the server (other:1b)" in details(steps)["agent ollama"]
    assert not ha.subentries


def test_assist_check_plans_and_a_porter_not_up_waits(witness, secrets, tmp_path, models):
    ha = FakeHA()  # a bare brain: no porter yet, no light born
    ha.ollama_down = True
    apply(witness, secrets, tmp_path, ha, check=False)  # the first boot, the LLM asleep
    ha.ollama_down = False
    st = states(apply(witness, secrets, tmp_path, ha, check=True))
    assert st["entry ollama"] == "would" and st["agent ollama"] == "would"
    assert not ha.entries.get("ollama") and not ha.flows
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    st = states(steps)
    assert st["entry ollama"] == "changed" and st["agent ollama"] == "changed"
    assert st["assist exposure"] == "ok" and "not born yet" in details(steps)["assist exposure"]
    assert st["assist pipeline"] == "waiting" and len(ha.pipelines) == 1


# --- the ears and the mouth (0.34) ------------------------------------------
def pipeline_of(ha, name="Maison témoin"):
    return next(p for p in ha.pipelines if p["name"] == name)


def doors(ha):
    """The ears' and the mouth's wyoming entries — the witness's satellite
    (a thing, `integration: wyoming`) holds one of its own, not a door."""
    return sorted(
        (e for e in ha.entries.get("wyoming", []) if e["_data"]["port"] in (10300, 10200)),
        key=lambda e: -e["_data"]["port"],
    )


def test_assist_voice_the_ears_the_mouth_and_the_mic(witness, secrets, tmp_path, models):
    ha = FakeHA()
    furnished_for_assist(ha)
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    st, why = states(steps), details(steps)
    assert st["entry wyoming stt"] == "changed" and st["entry wyoming tts"] == "changed"
    assert "faster-whisper" in why["entry wyoming stt"] and "piper" in why["entry wyoming tts"]
    stt, tts = doors(ha)
    assert stt["_data"] == {"host": "192.0.2.70", "port": 10300}
    assert tts["_data"] == {"host": "192.0.2.71", "port": 10200}
    # the engines: the registry's ids, the engines' own language tags, the voice
    assert st["voice stt"] == "ok" and st["voice tts"] == "ok"
    p = pipeline_of(ha)
    assert p["stt_engine"] == "stt.faster_whisper" and p["stt_language"] == "fr"
    assert p["tts_engine"] == "tts.piper" and p["tts_language"] == "fr_FR"
    assert p["tts_voice"] == "fr_FR-siwis-medium"
    assert p["conversation_engine"] == "conversation.porter" and ha.preferred == p["id"]
    # the phone asks from the living room
    assert st["mic Téléphone témoin"] == "changed"
    assert why["mic Téléphone témoin"] == "asks from living"
    living = next(a["area_id"] for a in ha.areas if a["name"] == "Salon")
    assert next(d for d in ha.devices if d["id"] == "dphone")["area_id"] == living
    # the second apply: nothing to do, no twin
    again = states(apply(witness, secrets, tmp_path, ha, check=False))
    assert again["entry wyoming stt"] == "ok" and again["entry wyoming tts"] == "ok"
    assert again["assist pipeline"] == "ok" and again["mic Téléphone témoin"] == "ok"
    assert len(doors(ha)) == 2


def test_assist_voice_a_door_that_does_not_answer_waits_and_the_pipeline_keeps_its_engines(
    witness, secrets, tmp_path, models
):
    ha = FakeHA()
    furnished_for_assist(ha)
    ha.off.add("192.0.2.70")  # the ears are down; the mouth answers
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    st, why = states(steps), details(steps)
    assert st["entry wyoming stt"] == "waiting" and "does not answer" in why["entry wyoming stt"]
    assert "voice stt" not in st and st["voice tts"] == "ok"
    p = pipeline_of(ha)
    assert p["stt_engine"] is None and p["tts_engine"] == "tts.piper"
    assert [e["_data"]["port"] for e in doors(ha)] == [10200]
    # the ears come back: the entry is made, the pipeline learns them, nothing else moves
    ha.off.clear()
    st = states(apply(witness, secrets, tmp_path, ha, check=False))
    assert st["entry wyoming stt"] == "changed" and st["entry wyoming tts"] == "ok"
    assert st["assist pipeline"] == "changed"
    assert pipeline_of(ha)["stt_engine"] == "stt.faster_whisper"


def test_assist_voice_a_moved_door_is_remade(witness, secrets, tmp_path, models, house_with):
    ha = FakeHA()
    furnished_for_assist(ha)
    apply(witness, secrets, tmp_path, ha, check=False)

    def moved(d):
        d["assist"]["voice"]["stt"]["url"] = "tcp://192.0.2.72:10300"

    house = load_house(house_with(moved))
    # check says what would move, touches nothing
    planned = apply(house, secrets, tmp_path, ha, check=True)
    assert states(planned)["entry wyoming stt"] == "would"
    assert "moved to tcp://192.0.2.72:10300" in details(planned)["entry wyoming stt"]
    assert len(doors(ha)) == 2
    st = states(apply(house, secrets, tmp_path, ha, check=False))
    assert st["entry wyoming stt"] == "changed" and st["entry wyoming tts"] == "ok"
    hosts = sorted(e["_data"]["host"] for e in doors(ha))
    assert hosts == ["192.0.2.71", "192.0.2.72"]
    assert pipeline_of(ha)["stt_engine"] == "stt.faster_whisper"


def test_assist_voice_a_voice_the_mouth_lacks_waits(witness, secrets, tmp_path, models, house_with):
    def nobody(d):
        d["assist"]["voice"]["tts"]["voice"] = "fr_FR-nobody"

    house = load_house(house_with(nobody))
    ha = FakeHA()
    furnished_for_assist(ha)
    steps = apply(house, secrets, tmp_path, ha, check=False)
    assert states(steps)["voice tts"] == "waiting"
    assert "fr_FR-siwis-medium" in details(steps)["voice tts"]
    p = pipeline_of(ha)
    assert p["stt_engine"] == "stt.faster_whisper" and p["tts_engine"] is None


def test_assist_voice_adopts_the_one_entry_it_finds_with_no_memory(
    witness, secrets, tmp_path, models
):
    ha = FakeHA()
    furnished_for_assist(ha)
    # the mouth's entry made by hand before the house named it
    e = ha._entry("wyoming", "piper", {"host": "192.0.2.71", "port": 10200})
    ha.entities.append(
        {
            "entity_id": "tts.piper",
            "platform": "wyoming",
            "unique_id": f"{e['entry_id']}-tts",
            "config_entry_id": e["entry_id"],
        }
    )
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    st, why = states(steps), details(steps)
    assert st["entry wyoming tts"] == "ok" and "adopted piper" in why["entry wyoming tts"]
    assert st["entry wyoming stt"] == "changed"
    assert len(doors(ha)) == 2 and pipeline_of(ha)["tts_engine"] == "tts.piper"


def one_door(d):
    """The house's voice behind ONE Wyoming door serving both verbs (0.37)."""
    d["assist"]["voice"] = {"url": "tcp://192.0.2.73:10300", "voice": "fr_FR-siwis-medium"}


def test_assist_voice_one_door_for_both_verbs(witness, secrets, tmp_path, models, house_with):
    house = load_house(house_with(one_door))
    ha = FakeHA()
    furnished_for_assist(ha)
    ha.bridges.add("192.0.2.73")
    steps = apply(house, secrets, tmp_path, ha, check=False)
    st, why = states(steps), details(steps)
    # one entry for the ears and the mouth, titled with the server's own word
    assert st["entry wyoming voice"] == "changed"
    assert (
        "the ears and the mouth" in why["entry wyoming voice"]
        and "openai" in why["entry wyoming voice"]
    )
    assert "entry wyoming stt" not in st and "entry wyoming tts" not in st
    assert [e["_data"] for e in doors(ha)] == [{"host": "192.0.2.73", "port": 10300}]
    # both engines read from the registry under that one entry
    assert st["voice stt"] == "ok" and st["voice tts"] == "ok"
    p = pipeline_of(ha)
    assert p["stt_engine"] == "stt.openai" and p["stt_language"] == "fr"
    assert p["tts_engine"] == "tts.openai" and p["tts_language"] == "fr_FR"
    assert p["tts_voice"] == "fr_FR-siwis-medium"
    # the second apply: nothing to do, no twin
    again = states(apply(house, secrets, tmp_path, ha, check=False))
    assert again["entry wyoming voice"] == "ok" and again["assist pipeline"] == "ok"
    assert len(doors(ha)) == 1


def test_assist_voice_two_doors_folded_into_one_remake_the_entries(
    witness, secrets, tmp_path, models, house_with
):
    ha = FakeHA()
    furnished_for_assist(ha)
    ha.bridges.add("192.0.2.73")
    apply(witness, secrets, tmp_path, ha, check=False)  # the two doors of 0.34
    assert len(doors(ha)) == 2
    house = load_house(house_with(one_door))
    # check says both verbs move, touches nothing
    planned = apply(house, secrets, tmp_path, ha, check=True)
    st = states(planned)
    assert st["entry wyoming stt"] == "would" and st["entry wyoming tts"] == "would"
    assert "moved to tcp://192.0.2.73:10300" in details(planned)["entry wyoming stt"]
    assert "entry wyoming voice" not in st and len(doors(ha)) == 2
    # apply: the two old entries go, one is made, the pipeline speaks through it
    steps = apply(house, secrets, tmp_path, ha, check=False)
    st, why = states(steps), details(steps)
    assert st["entry wyoming stt"] == "changed" and "the entry re-made" in why["entry wyoming stt"]
    assert (
        st["entry wyoming tts"] == "changed"
        and "was tcp://192.0.2.71:10200" in why["entry wyoming tts"]
    )
    assert st["entry wyoming voice"] == "changed" and "openai" in why["entry wyoming voice"]
    assert [e["_data"]["host"] for e in doors(ha)] == ["192.0.2.73"]
    p = pipeline_of(ha)
    assert p["stt_engine"] == "stt.openai" and p["tts_engine"] == "tts.openai"
    assert st["assist pipeline"] == "changed"
    again = states(apply(house, secrets, tmp_path, ha, check=False))
    assert again["entry wyoming voice"] == "ok" and len(doors(ha)) == 1


def test_assist_a_mic_the_brain_does_not_hold_waits(witness, secrets, tmp_path, models):
    ha = FakeHA()
    furnished_for_assist(ha)
    ha.devices = [d for d in ha.devices if d["id"] != "dphone"]
    steps = apply(witness, secrets, tmp_path, ha, check=False)
    assert states(steps)["mic Téléphone témoin"] == "waiting"
    assert "not in the brain yet" in details(steps)["mic Téléphone témoin"]
