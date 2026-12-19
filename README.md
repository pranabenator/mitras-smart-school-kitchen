# Mitra's Smart School Kitchen — RCID Scenario PoC

A deterministic, single-process Streamlit demonstrator for a school-built kitchen-assistant robot coordinating heterogeneous appliance participants.

## Run on Windows PowerShell

```powershell
py -m pip install -r .\requirements.txt
py -m streamlit run .\prototype\streamlit_app.py
```

Run the engine tests:

```powershell
py -m pip install -r .\requirements-dev.txt
py -m pytest -q
```

## Scenario

A teacher's English order requests vegetable pulao or tomato soup for 10–50 people, with a delivery horizon. Mitra's simulated CCI:

1. receives a simulated English speech-to-text transcript;
2. asks a simulated kitchen computer for the highest-rated matching recipe;
3. scales ingredient quantities;
4. inspects simulated visual estimates and refrigerator inventory;
5. discovers simulated appliance participants over Wi-Fi and Bluetooth;
6. negotiates task assignments and checks capabilities, freshness, permissions and protocol adapters;
7. proposes simulated stock replenishment where required;
8. executes the task trace only when the represented participants and prerequisites are ready.

The appliance set includes a kitchen scale, induction stove, microwave, air fryer, mixer, oven, refrigerator, dishwasher, kitchen computer and vision station. The OSGi case demonstrates a modeled adapter path through the kitchen computer. Translation does not bypass the oven participant's local permission decision.

## Fault scenarios

Use the sidebar to select a fault and create a new run:

- unknown OSGi protocol / adapter required;
- induction stove offline;
- stale refrigerator inventory;
- insufficient rice stock;
- dishwasher permission denied;
- recipe service unavailable;
- vision estimate conflicts with inventory.

A fault blocks or conditions the task plan. The operator can apply a corrective action, reconfigure, and try again. The event trace records the state transitions and can be exported as JSON.

## Architecture mapping

- Mitra: coordinating CCI / task initiator.
- Each appliance controller: an independently represented participant with local capabilities and authority.
- Wi-Fi and Bluetooth: transport paths, not the RCID coordination model.
- MQTT, REST, GATT, HTTP/JSON and OSGi: heterogeneous operational protocols.
- Kitchen-computer bridge: modeled protocol adapter; it does not confer authority.
- Recipe/task plan: proposed objective-bound configuration.
- Local acceptance and scoped action grants: participant-local decisions in the illustrative scenario.
- Vision and inventory: perception and freshness evidence.
- Repair and replanning: corrective action and epoch-changing configuration revision.

## Critical scope boundary

This is **not** a physical smart-kitchen deployment and is **not** a wire-level implementation of RCID v2. Speech transcription, recipe retrieval, visual estimates, Wi-Fi/Bluetooth discovery, device messaging, protocol translation, procurement and appliance execution are simulated. No live recipe website is queried, no camera model is run, no purchase is made and no physical device is controlled. The sample time/temperature fields are illustrative software values, not cooking instructions or validated food-safety settings. Real hardware work would require device-specific adapters, identity and trust, signed commands, local interlocks, safety certification, asynchronous fault handling and hardware-in-the-loop testing.

The accompanying manuscript insert deliberately distinguishes this scenario PoC from the existing RCID formal model, Lean development and original reference simulator. Do not describe it as proof of distributed correctness or physical interoperability.
