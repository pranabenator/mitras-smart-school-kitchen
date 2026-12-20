from __future__ import annotations
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import streamlit as st
from kitchen_engine import KitchenRun, RECIPES, FAULTS

st.set_page_config(page_title="Mitra's RCID Kitchen", layout="wide")
st.title("Mitra's Smart School Kitchen")
st.caption("An interactive, deterministic RCID-inspired PoC: heterogeneous kitchen participants cooperate on a school lunch order.")
st.warning("Simulation boundary: Wi-Fi, Bluetooth, speech transcription, recipe lookup, vision, procurement and appliance actions are simulated. This PoC does not connect to or operate physical devices, place orders, or validate food-safety settings.")

if "run" not in st.session_state:
    st.session_state.run = KitchenRun()
r = st.session_state.run

with st.sidebar:
    st.header("New kitchen order")
    recipe = st.selectbox("Dish", list(RECIPES), index=list(RECIPES).index(r.recipe), key="recipe_choice")
    servings = st.slider("People to serve", 10, 50, r.servings, 5, key="servings_choice")
    lead = st.select_slider("Serve in", options=[1,2,3,4], value=r.lead_hours, format_func=lambda x:f"{x} hours")
    fault = st.selectbox("Scenario to test", FAULTS, index=FAULTS.index(r.fault) if r.fault in FAULTS else 0)
    if st.button("Create new order / reset", type="primary", use_container_width=True):
        st.session_state.run = KitchenRun(recipe, servings, lead, fault)
        st.rerun()
    st.divider()
    st.caption("Colour key")
    st.markdown("🟢 Completed  ·  🟡 Current  ·  🔴 Decision / repair  ·  ⚪ Pending")
    st.divider()
    st.subheader("Mitra's journey tree")
    main_nodes = [
        ("1 · Teacher's order", r.stage >= 1, r.stage == 0, False),
        ("2 · Find a recipe", r.stage >= 2, r.stage == 1, r.status == "BLOCKED_RECIPE_SOURCE"),
        ("3 · Inspect and discover", r.stage >= 3, r.stage == 2, False),
        ("4 · Agree on the kitchen plan", r.stage >= 4, r.stage == 3, r.status in ("DECISION_REQUIRED", "EXECUTION_BLOCKED")),
        ("5 · Carry out the tasks", r.status == "COMPLETED", r.stage == 4 and r.status != "COMPLETED", False),
    ]
    for label, done, active, blocked in main_nodes:
        mark = "🟢" if done else ("🔴" if blocked else ("🟡" if active else "⚪"))
        st.markdown(f"{mark} **{label}**")
    if r.task_plan:
        st.caption("Task branches — each device decides locally")
        for task in r.task_plan:
            device = r.devices[task["device"]]
            blocked = (not device.online or not device.authorised or device.stale)
            mark = "🟢" if r.status == "COMPLETED" else ("🔴" if blocked else "🟡")
            st.markdown(f"　├─ {mark} {task['device']}: {task['action']}")
        if r.procurement:
            st.markdown("　└─ 🔴 Stock replenishment decision")

m1,m2,m3,m4=st.columns(4)
m1.metric("Order",r.recipe)
m2.metric("Servings",r.servings)
m3.metric("Time available",f"{r.lead_hours} h")
m4.metric("Kitchen state",r.status.replace("_"," "))

left,right=st.columns([1.15,1])
with left:
    st.subheader("1 · Teacher's spoken order")
    transcript=f"Please prepare {r.recipe.lower()} for {r.servings} students and teachers, ready in {r.lead_hours} hours."
    st.text_area("English speech-to-text transcript (simulated)", value=transcript, height=90, disabled=True)
    if st.button("Mitra: understand the order", disabled=r.stage>=1, use_container_width=True):
        r.receive_order(); st.rerun()
    st.subheader("2 · Recipe search")
    st.write("Mitra contacts the kitchen computer over simulated Wi-Fi. The computer searches its local demonstration catalogue and returns the highest-rated matching recipe.")
    if st.button("Search recipe catalogue", disabled=r.stage<1 or r.stage>=2 or r.status=="BLOCKED_RECIPE_SOURCE", use_container_width=True):
        ok=r.fetch_recipe()
        if not ok: st.error("Recipe source unavailable. Mitra will not invent a recipe.")
        st.rerun()
    if r.stage>=2:
        st.success(f"Selected: {r.recipe} · catalogue rating {r.recipe_rating:.1f}/5")
        st.json({"source":r.recipe_source,"scaled_ingredients":r.scaled_ingredients()})
    st.subheader("3 · See, discover and check")
    st.write("A simulated vision station estimates visible pantry contents. Mitra compares this with the refrigerator's digital stock record, then discovers appliance participants over Wi-Fi and Bluetooth.")
    if st.button("Inspect pantry and discover devices", disabled=r.stage<2 or r.stage>=3, use_container_width=True):
        r.inspect_and_discover(); st.rerun()

with right:
    st.subheader("Kitchen participants")
    for d in r.devices.values():
        status="ONLINE" if d.online else "OFFLINE"
        if not d.authorised: status+=" · PERMISSION NEEDED"
        if d.stale: status+=" · STALE DATA"
        st.markdown(f"**{d.name}** · {d.transport} · `{d.protocol}`  \n<small>{status} · adapter: {d.adapter}</small>", unsafe_allow_html=True)
    st.subheader("4 · Negotiate the shared plan")
    st.write("Mitra proposes recipe-specific tasks, quantities and device roles. Each participant retains its own local authority to accept or reject its task.")
    if st.button("Build task plan and check local constraints", disabled=r.stage<3 or r.stage>=4, use_container_width=True):
        blockers,missing=r.negotiate_and_plan()
        if blockers: st.error("Needs attention: "+"; ".join(blockers))
        if missing: st.warning("Stock shortfall: "+json.dumps(missing))
        st.rerun()
    if r.task_plan:
        st.dataframe(r.task_plan, use_container_width=True, hide_index=True)
        if r.procurement:
            st.warning("Mitra requests replenishment through the kitchen computer. Approval below is simulated; it does not place a real order.")
            if st.button("Approve simulated replenishment", use_container_width=True):
                r.approve_stock(); st.rerun()
    if r.status in ("DECISION_REQUIRED","EXECUTION_BLOCKED","BLOCKED_RECIPE_SOURCE"):
        st.error("A decision or repair is required before execution.")
        if st.button("Apply corrective action and reconfigure", use_container_width=True):
            repaired=r.repair_fault()
            st.info("; ".join(repaired) if repaired else "No automatic repair was available; inspect the scenario.")
            st.rerun()
    st.subheader("5 · Execute")
    if st.button("Execute agreed kitchen plan", disabled=r.stage<4 or r.status=="COMPLETED", type="primary", use_container_width=True):
        if r.execute(): st.success("The simulated kitchen completed the task plan.")
        else: st.error("Execution blocked. Resolve the outstanding conditions first.")
        st.rerun()
    if r.status=="COMPLETED": st.success("Order completed in the simulation. No real food was prepared.")

st.divider()
st.subheader("What just happened?")
st.caption("Left: plain-language event story. Right: machine-readable evidence and RCID mapping.")
if r.events:
    e1,e2=st.columns(2)
    with e1:
        for ev in r.events[-5:]:
            st.markdown(f"**{ev['seq']}. {ev['event'].replace('_',' ').title()}**")
            st.write(ev["story"])
    with e2:
        with st.expander("Event JSON", expanded=True): st.json(r.events)
        with st.expander("RCID concept mapping"):
            st.json({"robot":"coordinating CCI","appliances":"participant-local CCIs","Wi-Fi/Bluetooth":"transport paths, not RCID itself","MQTT/REST/GATT/OSGi":"native operational protocols","kitchen-computer bridge":"protocol adapter / capability update candidate","task plan":"objective-bound proposed configuration / NCS","participant acceptance":"epoch- & HMAC-bound local acceptance","scoped appliance action":"participant-local grant and execution mandate","inventory/vision":"perception and freshness evidence","replanning":"epoch-revoking correction & reconfiguration","spend_ledger":r.spend_ledger,"SCM":"objective-bound cooperative assembly (illustrative mapping)"})
else:
    st.info("Start by asking Mitra to understand the teacher's order.")

with st.expander("Full run state / exportable trace"):
    st.json(r.export_state())
    st.download_button("Download run trace (JSON)", json.dumps(r.export_state(),indent=2), file_name="mitra_kitchen_rcid_trace.json", mime="application/json")
