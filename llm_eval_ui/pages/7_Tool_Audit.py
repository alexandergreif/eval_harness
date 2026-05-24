"""Streamlit Page 7 — Tool-Description Audit.

UX specialist findings applied:
  - UX MEDIUM-5: per-tool Accept/Dismiss buttons. st.code(text) for suggestion
    preview. Generate self-documenting patch JSON with 'instruction' field.
  - UX HIGH-2: Set2 color scheme inherited from optimizer_widgets.
"""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor

import streamlit as st

from llm_eval import ParetoOptimizer, ToolAuditHarness, default_strategies
from llm_eval.blockbrain_client import BlockbrainClient
from llm_eval.optimizer.cost_estimator import (
    CB_RATE_TABLE,
    count_tokens,
    estimate_cb_cost,
    estimate_input_only,
)
from llm_eval_ui.state import build_eval_config, init_session_state

st.set_page_config(page_title="Tool Audit", layout="wide")
init_session_state()
st.title("Tool-Description Audit")

# ---------------------------------------------------------------------------
# Config + client
# ---------------------------------------------------------------------------

try:
    config = build_eval_config()
    bb_client = BlockbrainClient(config)
except Exception as exc:
    st.error(f"Configuration error: {exc}. Check the Settings page.")
    st.stop()

# ---------------------------------------------------------------------------
# Controls
# ---------------------------------------------------------------------------

bot_id = st.text_input(
    "Bot ID to audit",
    value=config.judge_bot_id or "",
    key="audit_bot_id",
)

col1, col2, col3 = st.columns(3)
with col1:
    aut_model = st.selectbox("Model", list(CB_RATE_TABLE.keys()), key="audit_model")
with col2:
    threshold = st.slider(
        "Fidelity threshold", 0.5, 1.0, 0.85, 0.05, key="audit_threshold"
    )
with col3:
    max_iter = st.slider(
        "Max iterations per tool", 1, 5, 3, key="audit_max_iter"
    )

# ---------------------------------------------------------------------------
# Load tool catalog
# ---------------------------------------------------------------------------

if st.button("Load tool catalog", key="audit_load"):
    if not bot_id.strip():
        st.error("Enter a Bot ID first.")
    else:
        try:
            details = bb_client.fetch_active_bot_details(bot_id.strip())
            st.session_state["audit_catalog"] = details
            st.success(f"Loaded bot: {details.get('name', bot_id)}")
        except Exception as exc:
            st.error(f"Failed to load bot details: {exc}")

# ---------------------------------------------------------------------------
# Display catalog + run audit
# ---------------------------------------------------------------------------

catalog = st.session_state.get("audit_catalog")
if catalog:
    # Extract agent task prompts as "tool descriptions"
    tools = [
        {
            "name": t.get("name") or t.get("_id", "?"),
            "description": t.get("prompt") or t.get("description") or "",
        }
        for cat in catalog.get("agentTaskCategories", [])
        for t in cat.get("agentTasks", [])
        if (t.get("prompt") or t.get("description"))
    ]

    if not tools:
        st.info("No agent-task prompts found in this bot's catalog.")
    else:
        st.write(f"Found **{len(tools)}** agent-task prompts to audit.")

        if st.button("Run audit on all tools", type="primary", key="audit_run"):
            results: list[tuple[dict, object]] = []

            def _audit_one(tool: dict) -> tuple[dict, object]:
                harness = ToolAuditHarness(
                    original_description=tool["description"],
                    fidelity_judge=bb_client,
                    aut_model=aut_model,
                    cost_estimator=_CostFacade(),
                )
                opt = ParetoOptimizer(
                    harness=harness,
                    strategies=default_strategies(),
                    cost_estimator=None,
                    threshold=float(threshold),
                    max_iter=int(max_iter),
                    cb_budget=5_000,
                    concurrency=5,
                    shrink_llm=bb_client,
                )
                return tool, opt.optimize(tool["description"])

            with st.spinner("Running audit…"):
                with ThreadPoolExecutor(max_workers=4) as executor:
                    results = list(executor.map(_audit_one, tools))

            st.session_state["audit_results"] = results
            # Reset all accept/dismiss decisions
            for tool, _ in results:
                st.session_state.pop(f"audit_decision_{tool['name']}", None)

        # ----- Display results + Accept/Dismiss buttons (UX MEDIUM-5) -----
        audit_results = st.session_state.get("audit_results")
        if audit_results:
            total_saved = sum(r.baseline.cost - r.best.cost for _, r in audit_results)
            st.metric("Total estimated CB saved per typical call", total_saved)

            patches: list[dict] = []

            for tool, run in audit_results:
                tool_name = tool["name"]
                decision = st.session_state.get(f"audit_decision_{tool_name}")

                label = f"{tool_name} — {run.savings_pct:.0f}% saved — fidelity {run.best.score:.2f}"
                with st.expander(label, expanded=(decision is None)):
                    original_col, suggested_col = st.columns(2)

                    with original_col:
                        st.caption("Original")
                        # UX MEDIUM-5: st.code for suggestion preview
                        st.code(run.baseline.text, language="text")

                    with suggested_col:
                        st.caption("Suggested (best variant)")
                        st.code(run.best.text, language="text")

                    # UX MEDIUM-5: Accept/Dismiss buttons
                    btn_col1, btn_col2, _ = st.columns([1, 1, 4])
                    with btn_col1:
                        if st.button(
                            "Accept",
                            key=f"audit_accept_{tool_name}",
                            disabled=decision is not None,
                            type="primary",
                        ):
                            st.session_state[f"audit_decision_{tool_name}"] = "accepted"
                            st.rerun()
                    with btn_col2:
                        if st.button(
                            "Dismiss",
                            key=f"audit_dismiss_{tool_name}",
                            disabled=decision is not None,
                        ):
                            st.session_state[f"audit_decision_{tool_name}"] = "dismissed"
                            st.rerun()

                    if decision:
                        st.info(f"Decision: **{decision}**")

                    if decision == "accepted":
                        # UX MEDIUM-5: generate self-documenting patch JSON
                        patch = {
                            "tool_name": tool_name,
                            "action": "update_agent_task_prompt",
                            "instruction": (
                                f"Replace the system prompt of agent task '{tool_name}' "
                                f"with the optimized version below. "
                                f"Estimated CB saving: {run.savings_pct:.0f}%. "
                                f"Fidelity score: {run.best.score:.2f}."
                            ),
                            "original_prompt": run.baseline.text,
                            "optimized_prompt": run.best.text,
                            "baseline_cost_cb": run.baseline.cost,
                            "best_cost_cb": run.best.cost,
                            "savings_pct": round(run.savings_pct, 1),
                        }
                        patches.append(patch)
                        st.code(json.dumps(patch, indent=2), language="json")

            # Summary patch download
            accepted_patches = [
                p for tool, _ in (audit_results or [])
                if st.session_state.get(f"audit_decision_{tool['name']}") == "accepted"
                for p in patches
                if p["tool_name"] == tool["name"]
            ]
            if accepted_patches:
                st.download_button(
                    "Download accepted patches (JSON)",
                    data=json.dumps(accepted_patches, indent=2),
                    file_name="tool_audit_patches.json",
                    mime="application/json",
                    key="audit_download",
                )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class _CostFacade:
    """Bridges optimizer cost protocol to cost_estimator functions."""

    def estimate(
        self,
        *,
        model: str,
        prompt_text: str,
        completion_text: str,
    ) -> int:
        return estimate_cb_cost(
            model=model,
            prompt_tokens=count_tokens(prompt_text, model),
            completion_tokens=count_tokens(completion_text, model),
        )

    def estimate_input_only(self, *, model: str, text: str) -> int:
        return estimate_input_only(model=model, text=text)
