"""
Build LangGraph StateGraph from workflow JSON and run sequentially.
State: current handoff, run_id, node order, completed nodes.
"""

from typing import Any

from langgraph.graph import StateGraph, END, START
from langgraph.checkpoint.memory import MemorySaver

from orchestrator.executor import run_agent
from orchestrator.handoff import AgentHandoff, validate_handoff_for_input
from orchestrator.checkpoint import load_checkpoint, save_checkpoint
from api.ws.publish import publish_run_event_sync

from db.models import Workflow


def _get_nodes_and_edges(definition: dict[str, Any]) -> tuple[list[dict], list[dict]]:
    nodes = definition.get("nodes", [])
    edges = definition.get("edges", [])
    return nodes, edges


def _agent_node_ids(nodes: list[dict]) -> list[str]:
    """Return ordered agent node ids (by position or by edge source)."""
    agent_nodes = [n for n in nodes if n.get("type") == "agent" or "data" in n and n["data"].get("role_name")]
    if not agent_nodes:
        return []
    order: list[str] = []
    seen = set()
    for e in sorted(nodes, key=lambda x: x.get("position", {}).get("x", 0)):
        nid = e.get("id")
        if nid and nid not in seen and (e.get("type") == "agent" or (e.get("data") or {}).get("role_name")):
            order.append(nid)
            seen.add(nid)
    if order:
        return order
    return [n["id"] for n in agent_nodes if n.get("id")]


def build_graph(workflow: Workflow, run_id: str):
    """
    Build and compile a LangGraph StateGraph from workflow definition.
    State: {"handoff": AgentHandoff | None, "run_id": str, "current_index": int, "node_configs": dict, "node_order": list}.
    """
    definition = workflow.definition
    nodes_def, edges_def = _get_nodes_and_edges(definition)
    node_order = _agent_node_ids(nodes_def)
    node_configs = {}
    for n in nodes_def:
        nid = n.get("id")
        if nid and (n.get("type") == "agent" or (n.get("data") or {}).get("role_name")):
            node_configs[nid] = (n.get("data") or {}).copy()
            node_configs[nid]["id"] = nid

    class State(dict):
        handoff: Any
        run_id: str
        current_index: int
        node_configs: dict
        node_order: list

    def node_fn(state: dict) -> dict:
        # Run synchronously in thread for LangGraph; executor is async so we need sync wrapper
        import asyncio
        idx = state["current_index"]
        order = state["node_order"]
        configs = state["node_configs"]
        if idx >= len(order):
            return {**state, "handoff": state.get("handoff")}
        node_id = order[idx]
        config = configs.get(node_id, {})
        input_data = (state.get("handoff") or {}).get("output_data", state.get("input_payload", {}))
        if isinstance(input_data, dict) is False:
            input_data = {}
        handoff = asyncio.run(run_agent(node_id, state["run_id"], config, input_data))
        return {
            **state,
            "handoff": handoff.model_dump() if hasattr(handoff, "model_dump") else handoff,
            "current_index": idx + 1,
        }

    builder = StateGraph(dict)
    for i, nid in enumerate(node_order):
        builder.add_node(nid, node_fn)
    if node_order:
        builder.add_edge(START, node_order[0])
        for i in range(len(node_order) - 1):
            builder.add_edge(node_order[i], node_order[i + 1])
        builder.add_edge(node_order[-1], END)
    else:
        builder.add_edge(START, END)

    memory = MemorySaver()
    return builder.compile(checkpointer=memory)


async def run_workflow_sync(
    workflow: Workflow,
    run_id: str,
    input_payload: dict[str, Any],
    on_agent_complete: None | Any = None,
) -> dict[str, Any]:
    """
    Load checkpoint if any, run graph step-by-step, persist checkpoint after each step.
    Returns final state.
    """
    definition = workflow.definition
    nodes_def, _ = _get_nodes_and_edges(definition)
    node_order = _agent_node_ids(nodes_def)
    node_configs = {}
    for n in nodes_def:
        nid = n.get("id")
        if nid and (n.get("type") == "agent" or (n.get("data") or {}).get("role_name")):
            node_configs[nid] = (n.get("data") or {}).copy()
            node_configs[nid]["id"] = nid

    state = await load_checkpoint(run_id)
    if state is None:
        state = {
            "handoff": None,
            "run_id": run_id,
            "current_index": 0,
            "node_configs": node_configs,
            "node_order": node_order,
            "input_payload": input_payload,
        }

    from orchestrator.executor import run_agent

    while state["current_index"] < len(state["node_order"]):
        idx = state["current_index"]
        node_id = state["node_order"][idx]
        config = state["node_configs"].get(node_id, {})
        input_data = (state.get("handoff") or {}).get("output_data", state.get("input_payload", {}))
        if not isinstance(input_data, dict):
            input_data = {}
        publish_run_event_sync(run_id, {"type": "node_start", "node_id": node_id})
        handoff = await run_agent(node_id, run_id, config, input_data)
        if on_agent_complete:
            await on_agent_complete(handoff, input_data)
        state["handoff"] = handoff.model_dump()
        state["current_index"] = idx + 1
        await save_checkpoint(run_id, state)
        publish_run_event_sync(run_id, {
            "type": "node_end",
            "node_id": node_id,
            "status": handoff.status,
            "token_usage": handoff.token_usage.model_dump(),
        })
        if handoff.status == "failed":
            break
        if handoff.status == "awaiting_approval":
            break

    return state
