from typing import TypedDict, Literal, Annotated
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import HumanMessage, AIMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field
import json
import uuid
from datetime import datetime


# ===========================
# Order-to-Cash Orchestrator
# ===========================

class OrderToCashState(TypedDict):
    order_id: str
    customer_id: str
    items: list[dict]
    validation_result: dict | None
    inventory_check: dict | None
    fulfillment_plan: dict | None
    invoice: dict | None
    payment_result: dict | None
    reconciliation: dict | None
    human_task_id: str | None
    status: Literal[
        "pending", "validating", "checking_inventory", "fulfilling", 
        "invoicing", "collecting", "reconciling", "completed", "failed", "awaiting_human"
    ]
    error: str | None
    trace: list[dict]


async def validate_order_node(state: OrderToCashState) -> OrderToCashState:
    """Validate order against business rules"""
    trace = state.get("trace", [])
    trace.append({"step": "validate_order", "started_at": datetime.utcnow().isoformat()})
    
    # Simulate validation logic
    order_id = state["order_id"]
    items = state["items"]
    
    validation_errors = []
    for item in items:
        if item.get("quantity", 0) <= 0:
            validation_errors.append(f"Invalid quantity for item {item.get('sku')}")
        if item.get("unit_price", 0) <= 0:
            validation_errors.append(f"Invalid price for item {item.get('sku')}")
    
    result = {
        "valid": len(validation_errors) == 0,
        "errors": validation_errors,
        "validated_at": datetime.utcnow().isoformat()
    }
    
    trace.append({"step": "validate_order", "completed_at": datetime.utcnow().isoformat(), "result": result})
    
    if not result["valid"]:
        return {**state, "validation_result": result, "status": "failed", "error": "; ".join(validation_errors), "trace": trace}
    
    return {**state, "validation_result": result, "status": "checking_inventory", "trace": trace}


async def check_inventory_node(state: OrderToCashState) -> OrderToCashState:
    """Check inventory availability across warehouses"""
    trace = state.get("trace", [])
    trace.append({"step": "check_inventory", "started_at": datetime.utcnow().isoformat()})
    
    items = state["items"]
    inventory_result = {
        "available": True,
        "allocations": [],
        "shortages": [],
        "checked_at": datetime.utcnow().isoformat()
    }
    
    for item in items:
        # Simulate inventory check
        available_qty = 100  # Mock
        requested_qty = item.get("quantity", 0)
        
        if available_qty >= requested_qty:
            inventory_result["allocations"].append({
                "sku": item.get("sku"),
                "warehouse": "WH-001",
                "allocated_qty": requested_qty
            })
        else:
            inventory_result["available"] = False
            inventory_result["shortages"].append({
                "sku": item.get("sku"),
                "requested": requested_qty,
                "available": available_qty
            })
    
    trace.append({"step": "check_inventory", "completed_at": datetime.utcnow().isoformat(), "result": inventory_result})
    
    if not inventory_result["available"]:
        return {**state, "inventory_check": inventory_result, "status": "awaiting_human", "error": "Insufficient inventory", "trace": trace}
    
    return {**state, "inventory_check": inventory_result, "status": "fulfilling", "trace": trace}


async def create_fulfillment_node(state: OrderToCashState) -> OrderToCashState:
    """Create fulfillment plan and shipping labels"""
    trace = state.get("trace", [])
    trace.append({"step": "create_fulfillment", "started_at": datetime.utcnow().isoformat()})
    
    allocations = state["inventory_check"]["allocations"]
    
    fulfillment_plan = {
        "fulfillment_id": f"FUL-{uuid.uuid4().hex[:8].upper()}",
        "shipments": [
            {
                "shipment_id": f"SHP-{uuid.uuid4().hex[:8].upper()}",
                "warehouse": alloc["warehouse"],
                "items": [{"sku": alloc["sku"], "quantity": alloc["allocated_qty"]}],
                "carrier": "FedEx",
                "tracking_number": f"TRK{uuid.uuid4().hex[:12].upper()}"
            }
            for alloc in allocations
        ],
        "created_at": datetime.utcnow().isoformat()
    }
    
    trace.append({"step": "create_fulfillment", "completed_at": datetime.utcnow().isoformat(), "result": fulfillment_plan})
    
    return {**state, "fulfillment_plan": fulfillment_plan, "status": "invoicing", "trace": trace}


async def generate_invoice_node(state: OrderToCashState) -> OrderToCashState:
    """Generate invoice for the order"""
    trace = state.get("trace", [])
    trace.append({"step": "generate_invoice", "started_at": datetime.utcnow().isoformat()})
    
    items = state["items"]
    subtotal = sum(item.get("quantity", 0) * item.get("unit_price", 0) for item in items)
    tax = subtotal * 0.08  # 8% tax
    total = subtotal + tax
    
    invoice = {
        "invoice_id": f"INV-{uuid.uuid4().hex[:8].upper()}",
        "order_id": state["order_id"],
        "customer_id": state["customer_id"],
        "line_items": [
            {
                "sku": item.get("sku"),
                "description": item.get("description", ""),
                "quantity": item.get("quantity"),
                "unit_price": item.get("unit_price"),
                "line_total": item.get("quantity", 0) * item.get("unit_price", 0)
            }
            for item in items
        ],
        "subtotal": subtotal,
        "tax": tax,
        "total": total,
        "currency": "USD",
        "status": "open",
        "created_at": datetime.utcnow().isoformat()
    }
    
    trace.append({"step": "generate_invoice", "completed_at": datetime.utcnow().isoformat(), "result": invoice})
    
    return {**state, "invoice": invoice, "status": "collecting", "trace": trace}


async def process_payment_node(state: OrderToCashState) -> OrderToCashState:
    """Process payment for the invoice"""
    trace = state.get("trace", [])
    trace.append({"step": "process_payment", "started_at": datetime.utcnow().isoformat()})
    
    # Simulate payment processing
    payment_result = {
        "payment_id": f"PAY-{uuid.uuid4().hex[:8].upper()}",
        "invoice_id": state["invoice"]["invoice_id"],
        "amount": state["invoice"]["total"],
        "method": "credit_card",
        "status": "captured",
        "transaction_id": f"TXN{uuid.uuid4().hex[:16].upper()}",
        "processed_at": datetime.utcnow().isoformat()
    }
    
    trace.append({"step": "process_payment", "completed_at": datetime.utcnow().isoformat(), "result": payment_result})
    
    return {**state, "payment_result": payment_result, "status": "reconciling", "trace": trace}


async def reconcile_node(state: OrderToCashState) -> OrderToCashState:
    """Reconcile order-to-cash cycle"""
    trace = state.get("trace", [])
    trace.append({"step": "reconcile", "started_at": datetime.utcnow().isoformat()})
    
    reconciliation = {
        "reconciliation_id": f"REC-{uuid.uuid4().hex[:8].upper()}",
        "order_id": state["order_id"],
        "invoice_id": state["invoice"]["invoice_id"],
        "payment_id": state["payment_result"]["payment_id"],
        "fulfillment_id": state["fulfillment_plan"]["fulfillment_id"],
        "status": "matched",
        "discrepancies": [],
        "reconciled_at": datetime.utcnow().isoformat()
    }
    
    trace.append({"step": "reconcile", "completed_at": datetime.utcnow().isoformat(), "result": reconciliation})
    
    return {**state, "reconciliation": reconciliation, "status": "completed", "trace": trace}


async def human_approval_node(state: OrderToCashState) -> OrderToCashState:
    """Human-in-the-loop approval for exceptions"""
    trace = state.get("trace", [])
    trace.append({"step": "human_approval", "started_at": datetime.utcnow().isoformat(), "waiting_for": "human"})
    
    # This node signals the need for human intervention
    # The actual approval comes via the human_tasks API
    
    return {**state, "status": "awaiting_human", "trace": trace}


def build_order_to_cash_graph():
    workflow = StateGraph(OrderToCashState)
    
    workflow.add_node("validate_order", validate_order_node)
    workflow.add_node("check_inventory", check_inventory_node)
    workflow.add_node("create_fulfillment", create_fulfillment_node)
    workflow.add_node("generate_invoice", generate_invoice_node)
    workflow.add_node("process_payment", process_payment_node)
    workflow.add_node("reconcile", reconcile_node)
    workflow.add_node("human_approval", human_approval_node)
    
    workflow.set_entry_point("validate_order")
    
    workflow.add_edge("validate_order", "check_inventory")
    workflow.add_conditional_edges(
        "check_inventory",
        lambda state: "human_approval" if not state["inventory_check"]["available"] else "create_fulfillment",
        {
            "human_approval": "human_approval",
            "create_fulfillment": "create_fulfillment"
        }
    )
    workflow.add_edge("human_approval", END)  # Will resume via human task completion
    workflow.add_edge("create_fulfillment", "generate_invoice")
    workflow.add_edge("generate_invoice", "process_payment")
    workflow.add_edge("process_payment", "reconcile")
    workflow.add_edge("reconcile", END)
    
    return workflow.compile(checkpointer=MemorySaver())


# ===========================
# Reconciliation Agent
# ===========================

class ReconciliationState(TypedDict):
    source_systems: list[str]
    entity_type: str  # customer, product, order, invoice
    entity_ids: list[str]
    fetched_data: dict | None
    entity_resolution: dict | None
    conflicts: list[dict] | None
    resolutions: list[dict] | None
    human_task_id: str | None
    status: Literal["pending", "fetching", "resolving", "detecting", "resolving_conflicts", "applying", "completed", "failed", "awaiting_human"]
    error: str | None
    trace: list[dict]


async def fetch_sources_node(state: ReconciliationState) -> ReconciliationState:
    """Fetch data from all source systems"""
    trace = state.get("trace", [])
    trace.append({"step": "fetch_sources", "started_at": datetime.utcnow().isoformat()})
    
    # Simulate fetching from multiple systems
    fetched_data = {}
    for system in state["source_systems"]:
        fetched_data[system] = {
            "entity_type": state["entity_type"],
            "records": [
                {"id": eid, "system": system, "data": {"name": f"{state['entity_type']}-{eid}", "value": f"value-from-{system}"}}
                for eid in state["entity_ids"]
            ],
            "fetched_at": datetime.utcnow().isoformat()
        }
    
    trace.append({"step": "fetch_sources", "completed_at": datetime.utcnow().isoformat(), "systems": list(fetched_data.keys())})
    
    return {**state, "fetched_data": fetched_data, "status": "resolving", "trace": trace}


async def entity_resolution_node(state: ReconciliationState) -> ReconciliationState:
    """Resolve entities across systems (match same entity)"""
    trace = state.get("trace", [])
    trace.append({"step": "entity_resolution", "started_at": datetime.utcnow().isoformat()})
    
    # Simple matching by ID - in reality would use ML/entity resolution
    resolution = {
        "matched_groups": [],
        "unmatched": [],
        "resolved_at": datetime.utcnow().isoformat()
    }
    
    for entity_id in state["entity_ids"]:
        group = {"entity_id": entity_id, "records": {}}
        for system, data in state["fetched_data"].items():
            for record in data["records"]:
                if record["id"] == entity_id:
                    group["records"][system] = record
        if len(group["records"]) > 1:
            resolution["matched_groups"].append(group)
        else:
            resolution["unmatched"].append(entity_id)
    
    trace.append({"step": "entity_resolution", "completed_at": datetime.utcnow().isoformat(), "result": resolution})
    
    return {**state, "entity_resolution": resolution, "status": "detecting", "trace": trace}


async def detect_conflicts_node(state: ReconciliationState) -> ReconciliationState:
    """Detect conflicts in matched entities"""
    trace = state.get("trace", [])
    trace.append({"step": "detect_conflicts", "started_at": datetime.utcnow().isoformat()})
    
    conflicts = []
    for group in state["entity_resolution"]["matched_groups"]:
        # Compare values across systems
        values = {}
        for system, record in group["records"].items():
            # Simplified - compare specific fields
            key = str(record["data"])
            if key not in values:
                values[key] = []
            values[key].append(system)
        
        if len(values) > 1:
            # Conflict detected - different values across systems
            conflicts.append({
                "entity_id": group["entity_id"],
                "conflicting_values": values,
                "systems_involved": list(group["records"].keys()),
                "detected_at": datetime.utcnow().isoformat()
            })
    
    trace.append({"step": "detect_conflicts", "completed_at": datetime.utcnow().isoformat(), "conflicts_found": len(conflicts)})
    
    if conflicts:
        return {**state, "conflicts": conflicts, "status": "awaiting_human", "trace": trace}
    
    return {**state, "conflicts": [], "status": "applying", "trace": trace}


async def auto_resolve_node(state: ReconciliationState) -> ReconciliationState:
    """Auto-resolve simple conflicts (last-write-wins, source priority)"""
    trace = state.get("trace", [])
    trace.append({"step": "auto_resolve", "started_at": datetime.utcnow().isoformat()})
    
    resolutions = []
    for conflict in state.get("conflicts", []):
        # Source priority: ERP > CRM > WMS > Ecommerce
        priority = {"ERP": 4, "CRM": 3, "WMS": 2, "Ecommerce": 1}
        systems = conflict["systems_involved"]
        winner = max(systems, key=lambda s: priority.get(s, 0))
        winning_value = conflict["conflicting_values"][list(conflict["conflicting_values"].keys())[list(conflict["conflicting_values"].values()).index([winner])][0]]
        
        resolutions.append({
            "entity_id": conflict["entity_id"],
            "resolution": "source_priority",
            "winning_system": winner,
            "winning_value": winning_value,
            "resolved_at": datetime.utcnow().isoformat()
        })
    
    trace.append({"step": "auto_resolve", "completed_at": datetime.utcnow().isoformat(), "resolved": len(resolutions)})
    
    return {**state, "resolutions": resolutions, "status": "applying", "trace": trace}


async def human_resolution_node(state: ReconciliationState) -> ReconciliationState:
    """Human-in-the-loop for complex conflicts"""
    trace = state.get("trace", [])
    trace.append({"step": "human_resolution", "started_at": datetime.utcnow().isoformat(), "waiting_for": "human"})
    
    return {**state, "status": "awaiting_human", "trace": trace}


async def apply_resolutions_node(state: ReconciliationState) -> ReconciliationState:
    """Apply resolutions to target systems"""
    trace = state.get("trace", [])
    trace.append({"step": "apply_resolutions", "started_at": datetime.utcnow().isoformat()})
    
    applied = []
    for resolution in state.get("resolutions", []):
        applied.append({
            "entity_id": resolution["entity_id"],
            "applied_to": resolution["winning_system"],
            "value": resolution["winning_value"],
            "applied_at": datetime.utcnow().isoformat()
        })
    
    trace.append({"step": "apply_resolutions", "completed_at": datetime.utcnow().isoformat(), "applied": len(applied)})
    
    return {**state, "status": "completed", "trace": trace}


def build_reconciliation_graph():
    workflow = StateGraph(ReconciliationState)
    
    workflow.add_node("fetch_sources", fetch_sources_node)
    workflow.add_node("entity_resolution", entity_resolution_node)
    workflow.add_node("detect_conflicts", detect_conflicts_node)
    workflow.add_node("auto_resolve", auto_resolve_node)
    workflow.add_node("human_resolution", human_resolution_node)
    workflow.add_node("apply_resolutions", apply_resolutions_node)
    
    workflow.set_entry_point("fetch_sources")
    workflow.add_edge("fetch_sources", "entity_resolution")
    workflow.add_edge("entity_resolution", "detect_conflicts")
    workflow.add_conditional_edges(
        "detect_conflicts",
        lambda state: "auto_resolve" if state.get("conflicts") and len(state["conflicts"]) < 5 else "human_resolution",
        {
            "auto_resolve": "auto_resolve",
            "human_resolution": "human_resolution"
        }
    )
    workflow.add_edge("auto_resolve", "apply_resolutions")
    workflow.add_edge("human_resolution", END)  # Resume via human task
    workflow.add_edge("apply_resolutions", END)
    
    return workflow.compile(checkpointer=MemorySaver())


# ===========================
# SIM Lifecycle Agent
# ===========================

class SIMLifecycleState(TypedDict):
    sim_id: str
    operation: Literal["provision", "activate", "suspend", "resume", "deactivate", "change_plan"]
    iccid: str | None
    imsi: str | None
    msisdn: str | None
    profile_id: str | None  # eSIM profile
    sm_dp_response: dict | None
    network_status: dict | None
    billing_update: dict | None
    crm_update: dict | None
    audit_entry: dict | None
    human_task_id: str | None
    status: Literal["pending", "provisioning", "activating", "updating_network", "updating_billing", "updating_crm", "auditing", "completed", "failed", "awaiting_human"]
    error: str | None
    trace: list[dict]


async def provision_sim_node(state: SIMLifecycleState) -> SIMLifecycleState:
    """Provision SIM/eSIM via SM-DP+"""
    trace = state.get("trace", [])
    trace.append({"step": "provision_sim", "started_at": datetime.utcnow().isoformat()})
    
    # Simulate SM-DP+ provisioning
    sm_dp_response = {
        "transaction_id": f"TXN-{uuid.uuid4().hex[:12].upper()}",
        "iccid": state.get("iccid") or f"890123456789{uuid.uuid4().hex[:6].upper()}",
        "imsi": state.get("imsi") or f"310260{uuid.uuid4().hex[:9].upper()}",
        "profile_id": f"PROF-{uuid.uuid4().hex[:8].upper()}",
        "status": "provisioned",
        "provisioned_at": datetime.utcnow().isoformat()
    }
    
    trace.append({"step": "provision_sim", "completed_at": datetime.utcnow().isoformat(), "result": sm_dp_response})
    
    return {**state, "sm_dp_response": sm_dp_response, "iccid": sm_dp_response["iccid"], "status": "activating", "trace": trace}


async def activate_profile_node(state: SIMLifecycleState) -> SIMLifecycleState:
    """Activate SIM profile on network"""
    trace = state.get("trace", [])
    trace.append({"step": "activate_profile", "started_at": datetime.utcnow().isoformat()})
    
    # Simulate network activation
    network_status = {
        "iccid": state["iccid"],
        "imsi": state["sm_dp_response"]["imsi"],
        "status": "active",
        "network": "Verizon",
        "apn": "internet",
        "activated_at": datetime.utcnow().isoformat()
    }
    
    trace.append({"step": "activate_profile", "completed_at": datetime.utcnow().isoformat(), "result": network_status})
    
    return {**state, "network_status": network_status, "status": "updating_billing", "trace": trace}


async def update_billing_node(state: SIMLifecycleState) -> SIMLifecycleState:
    """Update billing system with SIM activation"""
    trace = state.get("trace", [])
    trace.append({"step": "update_billing", "started_at": datetime.utcnow().isoformat()})
    
    billing_update = {
        "sim_id": state["sim_id"],
        "iccid": state["iccid"],
        "plan_id": "plan_5g_unlimited",
        "billing_status": "active",
        "billing_cycle_start": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat()
    }
    
    trace.append({"step": "update_billing", "completed_at": datetime.utcnow().isoformat(), "result": billing_update})
    
    return {**state, "billing_update": billing_update, "status": "updating_crm", "trace": trace}


async def update_crm_node(state: SIMLifecycleState) -> SIMLifecycleState:
    """Update CRM with SIM details"""
    trace = state.get("trace", [])
    trace.append({"step": "update_crm", "started_at": datetime.utcnow().isoformat()})
    
    crm_update = {
        "sim_id": state["sim_id"],
        "customer_id": f"CUST-{uuid.uuid4().hex[:8].upper()}",
        "iccid": state["iccid"],
        "msisdn": state.get("msisdn") or f"+1555{uuid.uuid4().hex[:7].upper()}",
        "status": "active",
        "device_id": None,
        "updated_at": datetime.utcnow().isoformat()
    }
    
    trace.append({"step": "update_crm", "completed_at": datetime.utcnow().isoformat(), "result": crm_update})
    
    return {**state, "crm_update": crm_update, "status": "auditing", "trace": trace}


async def create_audit_entry_node(state: SIMLifecycleState) -> SIMLifecycleState:
    """Create audit trail entry"""
    trace = state.get("trace", [])
    trace.append({"step": "create_audit_entry", "started_at": datetime.utcnow().isoformat()})
    
    audit_entry = {
        "audit_id": f"AUD-{uuid.uuid4().hex[:8].upper()}",
        "sim_id": state["sim_id"],
        "operation": state["operation"],
        "iccid": state["iccid"],
        "previous_state": None,
        "new_state": "active",
        "systems_updated": ["SM-DP+", "Network", "Billing", "CRM"],
        "performed_by": "agent",
        "timestamp": datetime.utcnow().isoformat()
    }
    
    trace.append({"step": "create_audit_entry", "completed_at": datetime.utcnow().isoformat(), "result": audit_entry})
    
    return {**state, "audit_entry": audit_entry, "status": "completed", "trace": trace}


async def suspend_sim_node(state: SIMLifecycleState) -> SIMLifecycleState:
    """Suspend SIM service"""
    trace = state.get("trace", [])
    trace.append({"step": "suspend_sim", "started_at": datetime.utcnow().isoformat()})
    
    network_status = {
        "iccid": state["iccid"],
        "status": "suspended",
        "reason": "customer_request",
        "suspended_at": datetime.utcnow().isoformat()
    }
    
    trace.append({"step": "suspend_sim", "completed_at": datetime.utcnow().isoformat(), "result": network_status})
    
    return {**state, "network_status": network_status, "status": "auditing", "trace": trace}


def build_sim_lifecycle_graph():
    workflow = StateGraph(SIMLifecycleState)
    
    workflow.add_node("provision_sim", provision_sim_node)
    workflow.add_node("activate_profile", activate_profile_node)
    workflow.add_node("update_billing", update_billing_node)
    workflow.add_node("update_crm", update_crm_node)
    workflow.add_node("create_audit_entry", create_audit_entry_node)
    workflow.add_node("suspend_sim", suspend_sim_node)
    
    workflow.set_entry_point("provision_sim")
    workflow.add_edge("provision_sim", "activate_profile")
    workflow.add_edge("activate_profile", "update_billing")
    workflow.add_edge("update_billing", "update_crm")
    workflow.add_edge("update_crm", "create_audit_entry")
    workflow.add_edge("create_audit_entry", END)
    
    # Suspend path (for suspend operation)
    workflow.add_edge("suspend_sim", "create_audit_entry")
    
    return workflow.compile(checkpointer=MemorySaver())


# ===========================
# DMS Integration Agent
# ===========================

class DMSIntegrationState(TypedDict):
    dealership_id: str
    dms_type: str  # CDK, Reynolds, Dealertrack
    operation: Literal["sync_inventory", "sync_pricing", "sync_incentives", "sync_customers", "push_to_digital_retailing"]
    inventory_data: list[dict] | None
    pricing_data: list[dict] | None
    incentives_data: list[dict] | None
    customer_data: list[dict] | None
    digital_retailing_push: dict | None
    conflicts: list[dict] | None
    human_task_id: str | None
    status: Literal["pending", "fetching_dms", "normalizing", "detecting_conflicts", "resolving", "pushing_retailing", "completed", "failed", "awaiting_human"]
    error: str | None
    trace: list[dict]


async def fetch_dms_data_node(state: DMSIntegrationState) -> DMSIntegrationState:
    """Fetch data from DMS system"""
    trace = state.get("trace", [])
    trace.append({"step": "fetch_dms_data", "started_at": datetime.utcnow().isoformat()})
    
    # Simulate DMS data fetch
    if state["operation"] == "sync_inventory":
        data = {
            "vehicles": [
                {"vin": f"VIN{uuid.uuid4().hex[:11].upper()}", "make": "Toyota", "model": "Camry", "year": 2024, "price": 28000, "status": "available"},
                {"vin": f"VIN{uuid.uuid4().hex[:11].upper()}", "make": "Honda", "model": "Accord", "year": 2024, "price": 27500, "status": "available"},
            ],
            "fetched_at": datetime.utcnow().isoformat()
        }
    elif state["operation"] == "sync_pricing":
        data = {
            "pricing": [
                {"vin": "VIN123", "msrp": 28000, "dealer_discount": 1500, "final_price": 26500},
            ],
            "fetched_at": datetime.utcnow().isoformat()
        }
    else:
        data = {"fetched_at": datetime.utcnow().isoformat()}
    
    trace.append({"step": "fetch_dms_data", "completed_at": datetime.utcnow().isoformat(), "operation": state["operation"]})
    
    if state["operation"] == "sync_inventory":
        return {**state, "inventory_data": data.get("vehicles", []), "status": "normalizing", "trace": trace}
    elif state["operation"] == "sync_pricing":
        return {**state, "pricing_data": data.get("pricing", []), "status": "normalizing", "trace": trace}
    
    return {**state, "status": "normalizing", "trace": trace}


async def normalize_data_node(state: DMSIntegrationState) -> DMSIntegrationState:
    """Normalize DMS data to common schema"""
    trace = state.get("trace", [])
    trace.append({"step": "normalize_data", "started_at": datetime.utcnow().isoformat()})
    
    # Normalize based on operation
    normalized = {"normalized_at": datetime.utcnow().isoformat()}
    
    if state.get("inventory_data"):
        normalized["inventory"] = [
            {
                "external_id": v["vin"],
                "make": v["make"],
                "model": v["model"],
                "year": v["year"],
                "price": v["price"],
                "status": v["status"],
                "source_dms": state["dms_type"],
                "dealership_id": state["dealership_id"]
            }
            for v in state["inventory_data"]
        ]
    if state.get("pricing_data"):
        normalized["pricing"] = [
            {
                "external_id": p["vin"],
                "msrp": p["msrp"],
                "discount": p["dealer_discount"],
                "sale_price": p["final_price"],
                "source_dms": state["dms_type"]
            }
            for p in state["pricing_data"]
        ]
    
    trace.append({"step": "normalize_data", "completed_at": datetime.utcnow().isoformat()})
    
    return {**state, **normalized, "status": "detecting_conflicts", "trace": trace}


async def detect_conflicts_dms_node(state: DMSIntegrationState) -> DMSIntegrationState:
    """Detect conflicts with existing data"""
    trace = state.get("trace", [])
    trace.append({"step": "detect_conflicts", "started_at": datetime.utcnow().isoformat()})
    
    # Simulate conflict detection
    conflicts = []
    
    if state.get("inventory"):
        for vehicle in state["inventory"]:
            # Check if price differs from digital retailing
            if vehicle["price"] > 30000:  # Mock condition
                conflicts.append({
                    "type": "price_mismatch",
                    "external_id": vehicle["external_id"],
                    "dms_price": vehicle["price"],
                    "retailing_price": vehicle["price"] - 500,
                    "detected_at": datetime.utcnow().isoformat()
                })
    
    trace.append({"step": "detect_conflicts", "completed_at": datetime.utcnow().isoformat(), "conflicts_found": len(conflicts)})
    
    if conflicts:
        return {**state, "conflicts": conflicts, "status": "awaiting_human", "trace": trace}
    
    return {**state, "conflicts": [], "status": "pushing_retailing", "trace": trace}


async def push_to_digital_retailing_node(state: DMSIntegrationState) -> DMSIntegrationState:
    """Push normalized data to digital retailing platform"""
    trace = state.get("trace", [])
    trace.append({"step": "push_to_digital_retailing", "started_at": datetime.utcnow().isoformat()})
    
    push_result = {
        "push_id": f"PUSH-{uuid.uuid4().hex[:8].upper()}",
        "dealership_id": state["dealership_id"],
        "records_pushed": len(state.get("inventory", [])) + len(state.get("pricing", [])),
        "platform": "DigitalRetailingPro",
        "status": "success",
        "pushed_at": datetime.utcnow().isoformat()
    }
    
    trace.append({"step": "push_to_digital_retailing", "completed_at": datetime.utcnow().isoformat(), "result": push_result})
    
    return {**state, "digital_retailing_push": push_result, "status": "completed", "trace": trace}


async def human_conflict_resolution_node(state: DMSIntegrationState) -> DMSIntegrationState:
    """Human resolution for DMS conflicts"""
    trace = state.get("trace", [])
    trace.append({"step": "human_conflict_resolution", "started_at": datetime.utcnow().isoformat(), "waiting_for": "human"})
    
    return {**state, "status": "awaiting_human", "trace": trace}


def build_dms_integration_graph():
    workflow = StateGraph(DMSIntegrationState)
    
    workflow.add_node("fetch_dms_data", fetch_dms_data_node)
    workflow.add_node("normalize_data", normalize_data_node)
    workflow.add_node("detect_conflicts", detect_conflicts_dms_node)
    workflow.add_node("push_to_digital_retailing", push_to_digital_retailing_node)
    workflow.add_node("human_conflict_resolution", human_conflict_resolution_node)
    
    workflow.set_entry_point("fetch_dms_data")
    workflow.add_edge("fetch_dms_data", "normalize_data")
    workflow.add_edge("normalize_data", "detect_conflicts")
    workflow.add_conditional_edges(
        "detect_conflicts",
        lambda state: "human_conflict_resolution" if state.get("conflicts") else "push_to_digital_retailing",
        {
            "human_conflict_resolution": "human_conflict_resolution",
            "push_to_digital_retailing": "push_to_digital_retailing"
        }
    )
    workflow.add_edge("human_conflict_resolution", END)
    workflow.add_edge("push_to_digital_retailing", END)
    
    return workflow.compile(checkpointer=MemorySaver())


# ===========================
# Cross-System Sync Agent
# ===========================

class CrossSystemSyncState(TypedDict):
    source_system: str
    target_systems: list[str]
    entity_type: str
    entity_data: dict
    change_type: Literal["create", "update", "delete"]
    cdc_events: list[dict] | None
    transformed_data: dict | None
    conflict_resolution: str | None  # crdt, last_write_wins, source_priority, manual
    sync_results: dict | None
    human_task_id: str | None
    status: Literal["pending", "capturing_cdc", "transforming", "resolving_conflicts", "syncing", "completed", "failed", "awaiting_human"]
    error: str | None
    trace: list[dict]


async def capture_cdc_node(state: CrossSystemSyncState) -> CrossSystemSyncState:
    """Capture change data capture events"""
    trace = state.get("trace", [])
    trace.append({"step": "capture_cdc", "started_at": datetime.utcnow().isoformat()})
    
    cdc_events = [{
        "event_id": f"EVT-{uuid.uuid4().hex[:8].upper()}",
        "source_system": state["source_system"],
        "entity_type": state["entity_type"],
        "entity_id": state["entity_data"].get("id"),
        "change_type": state["change_type"],
        "payload": state["entity_data"],
        "timestamp": datetime.utcnow().isoformat()
    }]
    
    trace.append({"step": "capture_cdc", "completed_at": datetime.utcnow().isoformat(), "events": len(cdc_events)})
    
    return {**state, "cdc_events": cdc_events, "status": "transforming", "trace": trace}


async def transform_data_node(state: CrossSystemSyncState) -> CrossSystemSyncState:
    """Transform data for each target system"""
    trace = state.get("trace", [])
    trace.append({"step": "transform_data", "started_at": datetime.utcnow().isoformat()})
    
    # Transform entity data for each target system
    transformed = {}
    for target in state["target_systems"]:
        if target == "CRM":
            transformed[target] = {
                "contact": {
                    "external_id": state["entity_data"].get("id"),
                    "email": state["entity_data"].get("email"),
                    "name": state["entity_data"].get("name"),
                    "phone": state["entity_data"].get("phone"),
                    "source": state["source_system"]
                }
            }
        elif target == "ERP":
            transformed[target] = {
                "customer": {
                    "customer_code": state["entity_data"].get("id"),
                    "name": state["entity_data"].get("name"),
                    "address": state["entity_data"].get("address"),
                    "payment_terms": "NET30",
                    "source": state["source_system"]
                }
            }
        elif target == "Marketing":
            transformed[target] = {
                "subscriber": {
                    "email": state["entity_data"].get("email"),
                    "first_name": state["entity_data"].get("name", "").split()[0] if state["entity_data"].get("name") else "",
                    "tags": ["synced", state["source_system"].lower()],
                    "source": state["source_system"]
                }
            }
    
    trace.append({"step": "transform_data", "completed_at": datetime.utcnow().isoformat(), "targets": list(transformed.keys())})
    
    return {**state, "transformed_data": transformed, "status": "resolving_conflicts", "trace": trace}


async def resolve_conflicts_crdt_node(state: CrossSystemSyncState) -> CrossSystemSyncState:
    """Resolve conflicts using CRDT (Conflict-free Replicated Data Types)"""
    trace = state.get("trace", [])
    trace.append({"step": "resolve_conflicts_crdt", "started_at": datetime.utcnow().isoformat()})
    
    # Simple CRDT-style merge - last-write-wins with vector clocks
    resolution = {
        "strategy": "crdt_lww",
        "merged_data": state["entity_data"],
        "vector_clock": {state["source_system"]: 1},
        "resolved_at": datetime.utcnow().isoformat()
    }
    
    trace.append({"step": "resolve_conflicts_crdt", "completed_at": datetime.utcnow().isoformat(), "result": resolution})
    
    return {**state, "conflict_resolution": "crdt", "status": "syncing", "trace": trace}


async def sync_to_targets_node(state: CrossSystemSyncState) -> CrossSystemSyncState:
    """Sync transformed data to target systems"""
    trace = state.get("trace", [])
    trace.append({"step": "sync_to_targets", "started_at": datetime.utcnow().isoformat()})
    
    sync_results = {}
    for target, data in state["transformed_data"].items():
        sync_results[target] = {
            "status": "success",
            "record_id": f"{target.lower()}-{uuid.uuid4().hex[:8]}",
            "synced_at": datetime.utcnow().isoformat()
        }
    
    trace.append({"step": "sync_to_targets", "completed_at": datetime.utcnow().isoformat(), "results": sync_results})
    
    return {**state, "sync_results": sync_results, "status": "completed", "trace": trace}


async def human_conflict_resolution_sync_node(state: CrossSystemSyncState) -> CrossSystemSyncState:
    """Human resolution for complex sync conflicts"""
    trace = state.get("trace", [])
    trace.append({"step": "human_conflict_resolution", "started_at": datetime.utcnow().isoformat(), "waiting_for": "human"})
    
    return {**state, "status": "awaiting_human", "trace": trace}


def build_cross_system_sync_graph():
    workflow = StateGraph(CrossSystemSyncState)
    
    workflow.add_node("capture_cdc", capture_cdc_node)
    workflow.add_node("transform_data", transform_data_node)
    workflow.add_node("resolve_conflicts_crdt", resolve_conflicts_crdt_node)
    workflow.add_node("sync_to_targets", sync_to_targets_node)
    workflow.add_node("human_conflict_resolution", human_conflict_resolution_sync_node)
    
    workflow.set_entry_point("capture_cdc")
    workflow.add_edge("capture_cdc", "transform_data")
    workflow.add_edge("transform_data", "resolve_conflicts_crdt")
    workflow.add_edge("resolve_conflicts_crdt", "sync_to_targets")
    workflow.add_edge("sync_to_targets", END)
    
    return workflow.compile(checkpointer=MemorySaver())


# ===========================
# Agent Registry
# ===========================

AGENT_REGISTRY = {
    "order_to_cash": {
        "name": "Order-to-Cash Orchestrator",
        "slug": "order-to-cash",
        "category": "finance",
        "description": "End-to-end order → fulfillment → invoice → payment → reconciliation",
        "graph_builder": build_order_to_cash_graph,
        "icon": "💰",
        "tags": ["finance", "order-management", "erp", "automation"],
        "difficulty": "advanced",
        "estimated_setup_time": "30 min",
        "requirements": ["OPENAI_API_KEY", "ERP_API_CREDENTIALS", "WMS_API_CREDENTIALS"],
        "config_schema": {
            "type": "object",
            "properties": {
                "erp_system": {"type": "string", "enum": ["sap", "oracle", "netsuite", "dynamics"]},
                "wms_system": {"type": "string", "enum": ["manhattan", "highjump", "korber", "custom"]},
                "payment_gateway": {"type": "string", "enum": ["stripe", "adyen", "braintree", "custom"]},
                "auto_approve_threshold": {"type": "number", "default": 10000}
            },
            "required": ["erp_system", "wms_system", "payment_gateway"]
        }
    },
    "reconciliation": {
        "name": "Cross-System Reconciliation Agent",
        "slug": "reconciliation",
        "category": "finance",
        "description": "Automated data reconciliation across ERP, CRM, and financial systems with ML-powered matching",
        "graph_builder": build_reconciliation_graph,
        "icon": "⚖️",
        "tags": ["finance", "reconciliation", "data-quality", "audit"],
        "difficulty": "intermediate",
        "estimated_setup_time": "20 min",
        "requirements": ["OPENAI_API_KEY", "ERP_API_CREDENTIALS", "CRM_API_CREDENTIALS"],
        "config_schema": {
            "type": "object",
            "properties": {
                "source_systems": {"type": "array", "items": {"type": "string"}},
                "entity_types": {"type": "array", "items": {"type": "string"}},
                "match_threshold": {"type": "number", "default": 0.85},
                "auto_resolve_enabled": {"type": "boolean", "default": True}
            },
            "required": ["source_systems", "entity_types"]
        }
    },
    "sim_lifecycle": {
        "name": "SIM/eSIM Lifecycle Agent",
        "slug": "sim-lifecycle",
        "category": "telecom",
        "description": "Complete SIM/eSIM lifecycle management: provisioning, activation, suspension, deactivation",
        "graph_builder": build_sim_lifecycle_graph,
        "icon": "📱",
        "tags": ["telecom", "sim", "esim", "iot", "provisioning"],
        "difficulty": "advanced",
        "estimated_setup_time": "45 min",
        "requirements": ["SM_DP_PLUS_CREDENTIALS", "BILLING_API_CREDENTIALS", "CRM_API_CREDENTIALS"],
        "config_schema": {
            "type": "object",
            "properties": {
                "sm_dp_plus_url": {"type": "string"},
                "sm_dp_plus_auth": {"type": "string"},
                "billing_system": {"type": "string", "enum": ["amdocs", "oracle_billing", "custom"]},
                "crm_system": {"type": "string", "enum": ["salesforce", "servicenow", "custom"]}
            },
            "required": ["sm_dp_plus_url", "sm_dp_plus_auth"]
        }
    },
    "dms_integration": {
        "name": "DMS Integration Agent",
        "slug": "dms-integration",
        "category": "automotive",
        "description": "Dealer Management System sync for inventory, pricing, incentives to digital retailing platforms",
        "graph_builder": build_dms_integration_graph,
        "icon": "🚗",
        "tags": ["automotive", "dms", "dealership", "inventory", "pricing"],
        "difficulty": "intermediate",
        "estimated_setup_time": "25 min",
        "requirements": ["DMS_API_CREDENTIALS", "DIGITAL_RETAILING_API_CREDENTIALS"],
        "config_schema": {
            "type": "object",
            "properties": {
                "dms_type": {"type": "string", "enum": ["cdk", "reynolds", "dealertrack", "custom"]},
                "dms_api_url": {"type": "string"},
                "dms_api_key": {"type": "string"},
                "retailing_platform": {"type": "string", "enum": ["carkit", "roadrunner", "custom"]}
            },
            "required": ["dms_type", "dms_api_url", "dms_api_key"]
        }
    },
    "cross_system_sync": {
        "name": "Cross-System Sync Agent",
        "slug": "cross-system-sync",
        "category": "platform",
        "description": "Real-time CDC-based synchronization with CRDT conflict resolution across any systems",
        "graph_builder": build_cross_system_sync_graph,
        "icon": "🔄",
        "tags": ["sync", "cdc", "crdt", "integration", "real-time"],
        "difficulty": "advanced",
        "estimated_setup_time": "35 min",
        "requirements": ["SOURCE_DB_CDC_CONFIG", "TARGET_API_CREDENTIALS"],
        "config_schema": {
            "type": "object",
            "properties": {
                "source_system": {"type": "string"},
                "target_systems": {"type": "array", "items": {"type": "string"}},
                "entity_types": {"type": "array", "items": {"type": "string"}},
                "conflict_strategy": {"type": "string", "enum": ["crdt", "last_write_wins", "source_priority", "manual"]}
            },
            "required": ["source_system", "target_systems", "entity_types"]
        }
    }
}