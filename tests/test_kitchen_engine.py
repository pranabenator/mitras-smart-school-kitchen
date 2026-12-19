import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"prototype"))
from kitchen_engine import KitchenRun

def test_successful_order_completes():
    r=KitchenRun("Vegetable pulao",30,2)
    r.receive_order(); assert r.fetch_recipe()
    r.inspect_and_discover(); blockers,missing=r.negotiate_and_plan()
    assert not blockers and not missing
    assert r.execute() is True
    assert r.status=="COMPLETED"

def test_unknown_osgi_protocol_uses_bridge():
    r=KitchenRun(fault="Unknown OSGi protocol (adapter required)")
    r.receive_order(); r.fetch_recipe(); r.inspect_and_discover(); r.negotiate_and_plan()
    assert r.protocol_bridge_used
    assert any(e["event"]=="protocol_translation" for e in r.events)

def test_offline_stove_blocks_until_repair_and_replan():
    r=KitchenRun(fault="Induction stove offline")
    r.receive_order(); r.fetch_recipe(); r.inspect_and_discover(); blockers,_=r.negotiate_and_plan()
    assert any("offline" in b for b in blockers)
    r.repair_fault(); r.negotiate_and_plan()
    assert r.execute()

def test_short_stock_requires_simulated_procurement():
    r=KitchenRun(fault="Insufficient rice in stock")
    r.receive_order(); r.fetch_recipe(); r.inspect_and_discover(); _,missing=r.negotiate_and_plan()
    assert "rice_kg" in missing
    assert r.procurement
    r.approve_stock(); r.repair_fault(); r.negotiate_and_plan()
    assert not r.procurement

def test_denied_dishwasher_permission_blocks_then_recovers():
    r=KitchenRun(fault="Dishwasher permission denied")
    r.receive_order(); r.fetch_recipe(); r.inspect_and_discover(); blockers,_=r.negotiate_and_plan()
    assert any("permission" in b for b in blockers)
    r.repair_fault(); r.negotiate_and_plan()
    assert r.execute()

def test_unavailable_recipe_source_fails_closed():
    r=KitchenRun(fault="Recipe service unavailable")
    r.receive_order()
    assert not r.fetch_recipe()
    assert r.status=="BLOCKED_RECIPE_SOURCE"

def test_serving_scaling():
    r=KitchenRun("Vegetable pulao",40)
    assert r.scaled_ingredients()["rice_kg"]==3.2

def test_stale_inventory_requires_refresh():
    r=KitchenRun(fault="Outdated refrigerator inventory")
    r.receive_order(); r.fetch_recipe(); r.inspect_and_discover(); blockers,_=r.negotiate_and_plan()
    assert any("stale inventory" in b for b in blockers)
    r.repair_fault(); r.negotiate_and_plan()
    assert r.execute()

def test_vision_inventory_conflict_is_recorded_and_corrected():
    r=KitchenRun(fault="Vision estimate conflicts with inventory")
    r.receive_order(); r.fetch_recipe(); r.inspect_and_discover()
    assert r.visual_estimates["rice_kg"] != r.inventory["rice_kg"]
    blockers,_=r.negotiate_and_plan()
    assert any("Vision estimate" in b for b in blockers)
    r.repair_fault()
    assert r.visual_estimates["rice_kg"] == r.inventory["rice_kg"]
