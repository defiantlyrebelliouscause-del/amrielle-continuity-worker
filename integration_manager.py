"""App-agnostic integration discovery and authorization registry.

This module describes adapters and records their lifecycle. It deliberately does
not perform network calls, acquire credentials, install apps, or grant scopes.
Those operations belong to separately reviewed, explicitly authorized adapters.
"""
from datetime import datetime, timezone
import re

ADAPTER_CATALOG = [
    {
        "id": "github_issue_comments",
        "name": "GitHub issue-comment bridge",
        "protocol": "github_rest",
        "direction": "bidirectional",
        "capabilities": ["message_receive", "message_send", "correlated_replies"],
        "auth_method": "github_app_or_authorized_token",
        "minimum_scopes": ["issues:write"],
        "risk": "medium",
        "status": "available",
        "requires_human_approval": True,
        "description": "Existing bounded cross-app message transport through issue #79.",
    },
    {
        "id": "generic_rest_readonly",
        "name": "Generic read-only REST adapter",
        "protocol": "https_json",
        "direction": "outbound",
        "capabilities": ["discover", "read"],
        "auth_method": "none_or_service_token",
        "minimum_scopes": ["read_only"],
        "risk": "low",
        "status": "planned",
        "requires_human_approval": False,
        "description": "Schema-validated HTTPS JSON reads with provenance and host allowlists.",
    },
    {
        "id": "oauth2_service",
        "name": "OAuth 2.0 service connector",
        "protocol": "oauth2",
        "direction": "bidirectional",
        "capabilities": ["discover", "read", "write_when_approved"],
        "auth_method": "oauth2_authorization_code",
        "minimum_scopes": ["per_service_minimum_scopes"],
        "risk": "medium",
        "status": "planned",
        "requires_human_approval": True,
        "description": "Per-service consent and revocable scopes; tokens remain in a secret store.",
    },
    {
        "id": "webhook_endpoint",
        "name": "Signed inbound webhook adapter",
        "protocol": "https_webhook",
        "direction": "inbound",
        "capabilities": ["event_receive"],
        "auth_method": "signature_verification",
        "minimum_scopes": ["endpoint_deployment", "signing_secret"],
        "risk": "medium",
        "status": "planned",
        "requires_human_approval": True,
        "description": "Hosted endpoint with signature verification, replay protection, and rate limits.",
    },
    {
        "id": "mcp_client",
        "name": "Model Context Protocol client",
        "protocol": "mcp",
        "direction": "bidirectional",
        "capabilities": ["tool_discovery", "tool_invoke"],
        "auth_method": "transport_specific",
        "minimum_scopes": ["per_server_authorization"],
        "risk": "medium",
        "status": "planned",
        "requires_human_approval": True,
        "description": "Discover tools and schemas; invoke only allowlisted tools within approved scopes.",
    },
]


def _clean(value, limit=300):
    return " ".join(str(value or "").split())[:limit]


def integration_registry(state=None):
    """Return catalog plus sanitized persisted lifecycle and audit metadata."""
    state = state if isinstance(state, dict) else {}
    saved = state.get("integration_registry", {})
    saved = saved if isinstance(saved, dict) else {}
    records = []
    for spec in ADAPTER_CATALOG:
        item = dict(spec)
        prior = saved.get(spec["id"], {})
        if isinstance(prior, dict):
            status = prior.get("lifecycle_status")
            if status in ("discovered", "selected", "awaiting_authorization",
                          "connected", "disabled", "blocked"):
                item["lifecycle_status"] = status
            for key in ("last_checked_utc", "last_result", "notes", "credential_reference"):
                value = prior.get(key)
                if isinstance(value, str):
                    item[key] = _clean(value, 300)
            # Never surface raw tokens, passwords, client secrets, or arbitrary state.
        item.setdefault("lifecycle_status", "catalogued" if item["status"] == "available" else "not_configured")
        records.append(item)
    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "adapter_count": len(records),
        "connected_count": sum(x["lifecycle_status"] == "connected" for x in records),
        "adapters": records,
    }


def select_integration(catalog, objective="", allowed_protocols=None):
    """Select a candidate for investigation; never changes lifecycle or grants access."""
    if not isinstance(catalog, dict) or not isinstance(catalog.get("adapters"), list):
        return None
    allowed = set(allowed_protocols or ("https_json", "oauth2", "https_webhook", "mcp", "github_rest"))
    candidates = [
        x for x in catalog["adapters"]
        if isinstance(x, dict)
        and x.get("status") in ("available", "planned")
        and x.get("protocol") in allowed
        and x.get("lifecycle_status") not in ("connected", "disabled", "blocked")
        and x.get("id")
    ]
    if not candidates:
        return None
    # Prefer low-risk, read-only capability; use the objective only as a tie-breaker.
    objective_terms = set(re.findall(r"[a-z0-9_]+", _clean(objective, 500).lower()))
    candidates.sort(key=lambda x: (
        0 if x.get("risk") == "low" else 1,
        0 if "read" in x.get("capabilities", []) and "write_when_approved" not in x.get("capabilities", []) else 1,
        -len(objective_terms.intersection(set(re.findall(r"[a-z0-9_]+", _clean(x.get("description"), 500).lower())))),
        x.get("id", ""),
    ))
    chosen = candidates[0]
    return {
        "adapter_id": chosen["id"],
        "name": chosen["name"],
        "protocol": chosen["protocol"],
        "capabilities": list(chosen.get("capabilities", [])),
        "risk": chosen.get("risk"),
        "required_authorization": list(chosen.get("minimum_scopes", [])),
        "decision": "investigate_only",
        "human_approval_required": bool(chosen.get("requires_human_approval", True)),
        "execution_permitted": False,
    }


def record_integration_decision(state, adapter_id, lifecycle_status, note=""):
    """Persist a bounded decision record, never credentials or permission grants."""
    valid = {x["id"] for x in ADAPTER_CATALOG}
    allowed_statuses = {"discovered", "selected", "awaiting_authorization", "connected",
                        "disabled", "blocked"}
    if adapter_id not in valid or lifecycle_status not in allowed_statuses:
        raise ValueError("Unknown adapter or invalid lifecycle status")
    if not isinstance(state, dict):
        raise TypeError("state must be a dictionary")
    registry = state.setdefault("integration_registry", {})
    if not isinstance(registry, dict):
        registry = state["integration_registry"] = {}
    previous = registry.get(adapter_id, {})
    previous = previous if isinstance(previous, dict) else {}
    previous.update({
        "lifecycle_status": lifecycle_status,
        "last_checked_utc": datetime.now(timezone.utc).isoformat(),
        "last_result": lifecycle_status,
        "notes": _clean(note, 300),
    })
    # Explicitly discard fields that must never be persisted here.
    for key in ("access_token", "refresh_token", "client_secret", "password", "api_key"):
        previous.pop(key, None)
    registry[adapter_id] = previous
    return dict(previous)
