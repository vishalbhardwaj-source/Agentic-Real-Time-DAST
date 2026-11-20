"""
App Knowledge Graph Engine.
Maintains a directed property graph of Endpoints, Parameters, Business Objects,
Roles, and State Machine Flows to power contextual vulnerability discovery.
"""

from typing import Dict, Any, List, Set, Optional
import networkx as nx

class AppKnowledgeGraph:
    def __init__(self):
        self.graph = nx.DiGraph()

    def add_endpoint(self, path: str, method: str, summary: str = "", classification: str = "active"):
        node_id = f"endpoint:{method.upper()}:{path}"
        self.graph.add_node(
            node_id,
            node_type="Endpoint",
            path=path,
            method=method.upper(),
            summary=summary,
            classification=classification
        )
        return node_id

    def add_business_object(self, object_name: str, canary_fields: Optional[List[str]] = None):
        node_id = f"object:{object_name}"
        self.graph.add_node(
            node_id,
            node_type="BusinessObject",
            name=object_name,
            canary_fields=canary_fields or []
        )
        return node_id

    def add_role(self, role_name: str):
        node_id = f"role:{role_name}"
        self.graph.add_node(node_id, node_type="Role", name=role_name)
        return node_id

    def add_flow_step(self, flow_name: str, step_order: int, endpoint_node_id: str):
        flow_id = f"flow:{flow_name}"
        if not self.graph.has_node(flow_id):
            self.graph.add_node(flow_id, node_type="Flow", name=flow_name)
        self.graph.add_edge(flow_id, endpoint_node_id, relationship="CONTAINS_STEP", order=step_order)

    def link_requires_role(self, endpoint_node_id: str, role_name: str):
        role_node_id = f"role:{role_name}"
        if not self.graph.has_node(role_node_id):
            self.add_role(role_name)
        self.graph.add_edge(endpoint_node_id, role_node_id, relationship="REQUIRES_ROLE")

    def link_produces_object(self, endpoint_node_id: str, object_name: str):
        obj_node_id = f"object:{object_name}"
        if not self.graph.has_node(obj_node_id):
            self.add_business_object(object_name)
        self.graph.add_edge(endpoint_node_id, obj_node_id, relationship="PRODUCES_OBJECT")

    def link_consumes_object(self, endpoint_node_id: str, object_name: str):
        obj_node_id = f"object:{object_name}"
        if not self.graph.has_node(obj_node_id):
            self.add_business_object(object_name)
        self.graph.add_edge(endpoint_node_id, obj_node_id, relationship="CONSUMES_OBJECT")

    def link_flow_precedence(self, first_endpoint_id: str, next_endpoint_id: str):
        self.graph.add_edge(first_endpoint_id, next_endpoint_id, relationship="PRECEDES_IN_FLOW")

    def get_endpoints_producing(self, object_name: str) -> List[Dict[str, Any]]:
        target_obj = f"object:{object_name}"
        producers = []
        for u, v, data in self.graph.edges(data=True):
            if v == target_obj and data.get("relationship") == "PRODUCES_OBJECT":
                producers.append(self.graph.nodes[u])
        return producers

    def get_endpoints_consuming(self, object_name: str) -> List[Dict[str, Any]]:
        target_obj = f"object:{object_name}"
        consumers = []
        for u, v, data in self.graph.edges(data=True):
            if v == target_obj and data.get("relationship") == "CONSUMES_OBJECT":
                consumers.append(self.graph.nodes[u])
        return consumers

    def to_dict(self) -> Dict[str, Any]:
        return {
            "nodes_count": self.graph.number_of_nodes(),
            "edges_count": self.graph.number_of_edges(),
            "nodes": [
                {"id": n, **data} for n, data in self.graph.nodes(data=True)
            ],
            "edges": [
                {"source": u, "target": v, **data} for u, v, data in self.graph.edges(data=True)
            ]
        }
