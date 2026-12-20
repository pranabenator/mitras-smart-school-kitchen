"""Deterministic RCID-inspired school-kitchen coordination demonstrator.

This is a single-process simulation. It does not discover, connect to, or actuate
physical appliances and does not implement a wire-level RCID protocol.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from typing import Any
import hashlib, json

RECIPES = {
    "Vegetable pulao": {
        "base_servings": 4,
        "ingredients": {"rice_kg": 0.32, "mixed_vegetables_kg": 0.40, "water_l": 0.64, "oil_l": 0.04},
        "tasks": [
            {"device": "Kitchen scale", "action": "weigh ingredients", "quantity": "scaled ingredient quantities", "setting": "tare before each ingredient", "time_setting": "not applicable", "temperature_setting": "not applicable"},
            {"device": "Mixer", "action": "prepare spice mixture", "quantity": "one batch", "setting": "low speed; short pulse", "time_setting": "3 x 5-second pulses (illustrative)", "temperature_setting": "not applicable"},
            {"device": "Induction stove", "action": "cook pulao", "quantity": "scaled batch", "setting": "recipe profile: simmer cycle", "time_setting": "18 min (illustrative only)", "temperature_setting": "95 C target (illustrative only)"},
            {"device": "Refrigerator", "action": "release verified ingredients", "quantity": "inventory reservation", "setting": "check freshness and stock", "time_setting": "before task release", "temperature_setting": "read-only freshness check"},
            {"device": "Dishwasher", "action": "clean used vessels", "quantity": "one load", "setting": "compatible-load check required", "time_setting": "validated cycle selected locally", "temperature_setting": "device-certified cycle only"},
            {"device": "Oven", "action": "warm serving trays", "quantity": "one tray batch", "setting": "low-temperature holding profile", "time_setting": "30 min (illustrative only)", "temperature_setting": "65 C target (illustrative only)"},
        ],
    },
    "Tomato soup": {
        "base_servings": 4,
        "ingredients": {"tomatoes_kg": 0.60, "onion_kg": 0.12, "water_l": 0.50, "oil_l": 0.03},
        "tasks": [
            {"device": "Kitchen scale", "action": "weigh ingredients", "quantity": "scaled ingredient quantities", "setting": "tare before each ingredient", "time_setting": "not applicable", "temperature_setting": "not applicable"},
            {"device": "Mixer", "action": "blend soup base", "quantity": "scaled batch", "setting": "lid-lock interlock required", "time_setting": "3 x 5-second pulses (illustrative)", "temperature_setting": "not applicable"},
            {"device": "Induction stove", "action": "heat soup", "quantity": "scaled batch", "setting": "recipe profile: controlled heating", "time_setting": "20 min (illustrative only)", "temperature_setting": "95 C target (illustrative only)"},
            {"device": "Microwave", "action": "optional reheat portions", "quantity": "portion batches", "setting": "container compatibility required"},
            {"device": "Dishwasher", "action": "clean used vessels", "quantity": "one load", "setting": "compatible-load check required", "time_setting": "validated cycle selected locally", "temperature_setting": "device-certified cycle only"},
            {"device": "Oven", "action": "warm serving trays", "quantity": "one tray batch", "setting": "low-temperature holding profile", "time_setting": "30 min (illustrative only)", "temperature_setting": "65 C target (illustrative only)"},
        ],
    },
}

@dataclass
class Device:
    name: str
    transport: str
    protocol: str
    capabilities: list[str]
    actions: list[str]
    online: bool = True
    authorised: bool = True
    stale: bool = False
    adapter: str = "native"

DEVICES = [
    Device("Kitchen scale", "Wi-Fi", "HTTP/JSON", ["weigh", "tare"], ["weigh"]),
    Device("Induction stove", "Wi-Fi", "MQTT", ["heat", "simmer", "temperature-control"], ["heat"]),
    Device("Microwave", "Bluetooth", "GATT", ["reheat", "time-control"], ["reheat"]),
    Device("Air fryer", "Wi-Fi", "REST", ["air-fry", "temperature-control"], ["air-fry"]),
    Device("Mixer", "Bluetooth", "GATT", ["blend", "pulse"], ["blend"]),
    Device("Oven", "Wi-Fi", "OSGi", ["bake", "temperature-control", "warm-hold"], ["warm-hold"], adapter="kitchen-computer-bridge"),
    Device("Refrigerator", "Wi-Fi", "MQTT", ["inventory", "reserve", "freshness"], ["read-inventory", "reserve-stock"]),
    Device("Dishwasher", "Bluetooth", "GATT", ["wash", "rinse", "dry"], ["wash"]),
    Device("Kitchen computer", "Wi-Fi", "HTTPS", ["recipe-search", "procurement", "protocol-translation"], ["search-recipe", "place-order", "translate-protocol"]),
    Device("Vision station", "Wi-Fi", "ONNX/REST", ["object-detection", "quantity-estimation"], ["inspect-pantry"]),
]

FAULTS = ["None — successful run", "Unknown OSGi protocol (adapter required)", "Induction stove offline", "Outdated refrigerator inventory", "Insufficient rice in stock", "Dishwasher permission denied", "Recipe service unavailable", "Vision estimate conflicts with inventory"]

class KitchenRun:
    def __init__(self, recipe: str="Vegetable pulao", servings: int=30, lead_hours: int=2, fault: str=FAULTS[0]):
        self.recipe = recipe
        self.servings = servings
        self.lead_hours = lead_hours
        self.fault = fault
        self.devices = {d.name: Device(**asdict(d)) for d in DEVICES}
        self.events: list[dict[str, Any]] = []
        self.stage = 0
        self.status = "ORDER_RECEIVED"
        self.recipe_source = "School kitchen computer's curated recipe catalogue (simulated)"
        self.recipe_rating = 4.9
        self.protocol_bridge_used = False
        self.procurement = []
        self.visual_estimates = {"rice_kg": 3.5, "mixed_vegetables_kg": 4.5, "tomatoes_kg": 5.0}
        self.inventory = {"rice_kg": 3.5, "mixed_vegetables_kg": 4.5, "water_l": 20.0, "oil_l": 1.0, "tomatoes_kg": 5.0, "onion_kg": 2.0}
        self.task_plan: list[dict[str, Any]] = []
        self.configuration_digest = ""
        self.epoch = 0
        self.session_secret = hashlib.sha256(f"{recipe}:{servings}:{lead_hours}:{fault}".encode()).hexdigest()
        self.accepted_envelopes: dict[str, dict[str, Any]] = {}
        self.revoked_epochs: set[int] = set()
        self.spend_ledger = {"initial": 100, "available": 100, "held": 0, "consumed": 0}
        self._apply_fault()
        self._event("order_received", "Teacher's spoken order transcribed", {"recipe": recipe, "servings": servings, "due_in_hours": lead_hours, "input_mode": "simulated English STT transcript"})

    def _apply_fault(self):
        if self.fault == "Induction stove offline": self.devices["Induction stove"].online = False
        elif self.fault == "Outdated refrigerator inventory": self.devices["Refrigerator"].stale = True
        elif self.fault == "Dishwasher permission denied": self.devices["Dishwasher"].authorised = False
        elif self.fault == "Unknown OSGi protocol (adapter required)": self.devices["Oven"].adapter = "required"
        elif self.fault == "Recipe service unavailable": self.devices["Kitchen computer"].online = False
        elif self.fault == "Vision estimate conflicts with inventory": self.visual_estimates["rice_kg"] = 0.2

    def _event(self, event: str, story: str, data: dict[str, Any] | None=None):
        self.events.append({"seq": len(self.events)+1, "event": event, "story": story, "state": self.status, "data": data or {}})

    def scaled_ingredients(self):
        r = RECIPES[self.recipe]
        factor = self.servings / r["base_servings"]
        return {k: round(v*factor, 2) for k,v in r["ingredients"].items()}

    def receive_order(self):
        if self.stage >= 1: return
        self.status = "ORDER_PARSED"
        self._event("stt_order_parsed", "Mitra understood the order and calculated the required serving count.", {"recipe": self.recipe, "servings": self.servings, "deadline_hours": self.lead_hours})
        self.stage = 1

    def fetch_recipe(self):
        if self.stage < 1: raise RuntimeError("Receive the order first")
        if self.fault == "Recipe service unavailable":
            self.status = "BLOCKED_RECIPE_SOURCE"
            self._event("recipe_lookup_failed", "The kitchen computer cannot reach the recipe catalogue. No unverified recipe will be used.", {"source": self.recipe_source})
            return False
        self.status = "RECIPE_SELECTED"
        self._event("recipe_selected", "The kitchen computer returned the highest-rated matching recipe in its simulated catalogue.", {"recipe": self.recipe, "rating": self.recipe_rating, "source": self.recipe_source, "scaled_ingredients": self.scaled_ingredients()})
        self.stage = max(self.stage, 2)
        return True

    def inspect_and_discover(self):
        if self.stage < 2: raise RuntimeError("Select a recipe first")
        self.status = "DISCOVERING_PARTICIPANTS"
        inventory = dict(self.inventory)
        if self.fault == "Insufficient rice in stock": inventory["rice_kg"] = 0.4
        self._event("visual_inventory_inspection", "The vision station estimates visible ingredients; Mitra compares those estimates with the refrigerator's digital inventory.", {"vision_estimates": self.visual_estimates, "inventory_record": inventory, "note": "Illustrative estimates; no real camera inference is performed in this PoC."})
        self._event("participant_discovery", "Mitra discovered the kitchen devices over simulated Wi-Fi and Bluetooth links.", {"participants": [{"name":d.name,"transport":d.transport,"protocol":d.protocol,"online":d.online} for d in self.devices.values()]})
        self.stage = 3

    def negotiate_and_plan(self):
        if self.stage < 3: raise RuntimeError("Discover the devices first")
        recipe = RECIPES[self.recipe]
        tasks = []
        blockers = []
        for item in recipe["tasks"]:
            d = self.devices[item["device"]]
            if not d.online: blockers.append(f"{d.name} is offline")
            if not d.authorised: blockers.append(f"{d.name} permission decision is required for the requested action")
            if d.stale: blockers.append(f"{d.name} reports stale inventory; refresh before planning")
            if d.protocol == "OSGi" and d.adapter in ("unknown", "required"):
                if self.fault == "Unknown OSGi protocol (adapter required)":
                    d.adapter = "kitchen-computer-bridge"
                    self.protocol_bridge_used = True
                    self._event("protocol_translation", "The oven uses an unfamiliar OSGi interface. The kitchen computer translates the task into the oven's supported command format; the oven still decides locally whether to accept it.", {"device": d.name, "native_protocol": "OSGi", "bridge": "Kitchen computer adapter", "target": "device-local command", "authorisation": "still checked by the oven participant"})
                else: blockers.append("Oven protocol is not understood")
            tasks.append({**item, "transport":d.transport, "protocol":d.protocol, "adapter":d.adapter, "participant_status":"READY" if d.online and d.authorised else "BLOCKED"})
        self.task_plan = tasks
        needed = self.scaled_ingredients()
        available = dict(self.inventory)
        if abs(self.visual_estimates.get("rice_kg", 0) - available.get("rice_kg", 0)) > 0.5:
            blockers.append("Vision estimate conflicts with refrigerator inventory; reconcile before execution")
        if self.fault == "Insufficient rice in stock": available["rice_kg"] = 0.4
        missing = {k: round(v-available.get(k,0),2) for k,v in needed.items() if available.get(k,0) < v}
        if missing:
            self.procurement = [{"ingredient":k,"quantity_to_order":v,"channel":"Kitchen computer procurement connector (simulated)"} for k,v in missing.items()]
            self._event("stock_replenishment_requested", "The refrigerator's stock is insufficient. Mitra asks the kitchen computer to prepare a replenishment order; it does not purchase anything in this PoC.", {"shortages":missing,"orders":self.procurement})
        self.epoch += 1
        config = {"objective":f"prepare {self.recipe} for {self.servings}","tasks":tasks,"missing_stock":missing,"epoch":self.epoch}
        self.configuration_digest = hashlib.sha256(json.dumps(config,sort_keys=True).encode()).hexdigest()
        self._event("configuration_proposed", "Mitra proposed one shared task plan. Each appliance must accept its own assigned task and enforce its local permission and safety rules.", {"epoch":self.epoch,"digest":self.configuration_digest,"task_plan":tasks,"blockers":blockers,"missing_stock":missing})
        self.status = "DECISION_REQUIRED" if blockers or missing else "PLAN_PROPOSED"
        self.stage = 4
        return blockers, missing

    def approve_stock(self):
        if not self.procurement: return
        self._event("procurement_approved_simulated", "The replenishment request is marked approved for this simulation only; no external order is placed.", {"orders":self.procurement})
        for item in self.procurement: self.inventory[item["ingredient"]] = self.inventory.get(item["ingredient"],0)+item["quantity_to_order"]
        self.procurement=[]

    def repair_fault(self):
        repaired=[]
        if self.fault == "Induction stove offline": self.devices["Induction stove"].online=True; repaired.append("Induction stove connection restored")
        if self.fault == "Outdated refrigerator inventory": self.devices["Refrigerator"].stale=False; repaired.append("Refrigerator inventory refreshed")
        if self.fault == "Dishwasher permission denied": self.devices["Dishwasher"].authorised=True; repaired.append("Dishwasher owner granted the scoped wash action")
        if self.fault == "Recipe service unavailable": self.devices["Kitchen computer"].online=True; repaired.append("Kitchen computer connection restored")
        if self.fault == "Unknown OSGi protocol (adapter required)": self.devices["Oven"].adapter="kitchen-computer-bridge"; self.protocol_bridge_used=True; repaired.append("OSGi adapter installed through the kitchen computer")
        if self.fault == "Insufficient rice in stock": self.approve_stock(); repaired.append("Missing stock replenished in simulation")
        if self.fault == "Vision estimate conflicts with inventory": self.visual_estimates["rice_kg"]=self.inventory["rice_kg"]; repaired.append("Conflicting visual estimate reconciled with verified inventory")
        self.fault = "None — successful run"
        self._event("corrective_reconfiguration", "Mitra recorded the repair and will propose a fresh configuration. Previous acceptance cannot be reused after a configuration change.", {"repairs":repaired,"new_epoch_required":True})
        if self.epoch > 0:
            self.revoked_epochs.add(self.epoch)
        self.accepted_envelopes.clear()
        self.configuration_digest = ""
        self.stage=3
        self.status="REPAIR_APPLIED"
        return repaired

    def _sign_envelope(self, participant: str, epoch: int, digest: str) -> str:
        msg = f"{participant}:{epoch}:{digest}:{self.session_secret}".encode()
        return hashlib.sha256(msg).hexdigest()

    def _verify_envelope(self, participant: str, env: dict[str, Any]) -> bool:
        if env.get("epoch") != self.epoch or env.get("epoch") in self.revoked_epochs:
            return False
        if env.get("digest") != self.configuration_digest or not self.configuration_digest:
            return False
        expected = self._sign_envelope(participant, env["epoch"], env["digest"])
        return env.get("hmac_handshake") == expected

    def execute(self):
        if self.stage < 4: raise RuntimeError("Negotiate a plan first")
        blockers=[]
        for t in self.task_plan:
            d=self.devices[t["device"]]
            if not d.online or not d.authorised or d.stale: blockers.append(t["device"])
        if blockers or self.procurement or not self.configuration_digest:
            self.status="EXECUTION_BLOCKED"
            self._event("execution_blocked", "Mitra refuses to start because one or more participants, digests, or required ingredients are not ready.", {"blocked_participants":blockers,"pending_procurement":self.procurement})
            return False
        self.status="EXECUTING"
        participants = sorted({t["device"] for t in self.task_plan})
        self.accepted_envelopes = {
            p: {"epoch": self.epoch, "digest": self.configuration_digest, "hmac_handshake": self._sign_envelope(p, self.epoch, self.configuration_digest)}
            for p in participants
        }
        for p, env in self.accepted_envelopes.items():
            if not self._verify_envelope(p, env):
                self.status = "EXECUTION_BLOCKED"
                self._event("handshake_verification_failed", f"Rejected stale or invalid handshake for {p}.", {"participant": p, "epoch": self.epoch})
                return False
        hold_amt = min(len(participants), self.spend_ledger["available"])
        self.spend_ledger["available"] -= hold_amt
        self.spend_ledger["held"] += hold_amt
        self._event("local_acceptance_and_grants", "Each selected appliance records signed acceptance bound to epoch and digest.", {"digest":self.configuration_digest,"epoch":self.epoch,"participants":participants,"envelopes":self.accepted_envelopes})
        for t in self.task_plan:
            self._event("task_dispatched", f"{t['device']} accepted its assigned task: {t['action']}.", t)
        self.spend_ledger["held"] -= hold_amt
        self.spend_ledger["consumed"] += hold_amt
        self.status="COMPLETED"
        self._event("objective_completed", "The simulated kitchen completed the requested task sequence. No physical appliance was operated and no food was prepared.", {"recipe":self.recipe,"servings":self.servings,"deadline_hours":self.lead_hours,"epoch":self.epoch})
        self.stage=5
        return True

    def export_state(self):
        return {"status":self.status,"recipe":self.recipe,"servings":self.servings,"lead_hours":self.lead_hours,"fault":self.fault,"epoch":self.epoch,"configuration_digest":self.configuration_digest,"protocol_bridge_used":self.protocol_bridge_used,"devices":{k:asdict(v) for k,v in self.devices.items()},"task_plan":self.task_plan,"procurement":self.procurement,"events":self.events}
