"""
Run Eval page — evaluate a single prompt/output pair.

UX-must-have-2: No st.form — mode selector controls dynamic input rendering.
UX-must-have-3: Setup guard if api_key or judge_bot_id missing.
UX-must-have-4: st.status for run-eval progress.
UX-must-have-6: Result card with 5-column top strip + dimensions + reasoning.
V0.2-SEC-5: First-render UI banner for golden mode model download.
"""
from __future__ import annotations

import streamlit as st

from llm_eval_ui.state import build_eval_config, init_session_state
from llm_eval_ui.widgets import error_panel, eval_result_card, setup_guard

if "settings" not in st.session_state:
    init_session_state()

setup_guard()

st.title("Run Evaluation")
st.markdown("Evaluate a single prompt/output pair using Judge or Golden mode.")

settings = st.session_state["settings"]

# ---------------------------------------------------------------------------
# Mode selector (UX-must-have-2: st.radio controls branches, no st.form)
# ---------------------------------------------------------------------------

mode = st.radio(
    "Evaluation Mode",
    options=["Judge", "Golden"],
    horizontal=True,
    help="Judge mode uses the LLM-as-Judge. Golden mode compares against a dataset.",
)

if mode == "Golden":
    st.info(
        "Golden mode requires the sentence-transformers embedding model (~80MB). "
        "On first use it will be downloaded from huggingface.co. "
        "This may take a moment."
    )

# ---------------------------------------------------------------------------
# Input fields
# ---------------------------------------------------------------------------

prompt = st.text_area(
    "Prompt",
    placeholder="Enter the original prompt / question here...",
    height=120,
)

output = st.text_area(
    "LLM Output",
    placeholder="Enter the LLM output to evaluate...",
    height=120,
)

model_name = st.text_input(
    "Model Name",
    placeholder="e.g. gpt-4o, anthropic-claude-sonnet-4",
    help="The model that produced the output above.",
)

eval_criteria = st.multiselect(
    "Evaluation Criteria",
    options=["accuracy", "consistency", "task_success", "hallucination_risk"],
    default=["accuracy", "consistency", "task_success", "hallucination_risk"],
    help="Which criteria to include in the judge prompt.",
)

threshold = st.number_input(
    "Pass Threshold",
    min_value=0.0,
    max_value=1.0,
    value=float(settings.default_threshold),
    step=0.05,
    help="Score >= threshold → PASSED.",
)

# ---------------------------------------------------------------------------
# Golden mode — dataset selection
# ---------------------------------------------------------------------------

golden_cases = None
golden_dataset_id_selected: str | None = None  # V0.2-F3: FK for saved datasets
if mode == "Golden":
    st.markdown("---")
    st.subheader("Golden Dataset")

    golden_source = st.radio(
        "Dataset Source",
        options=["Upload file", "Select saved dataset"],
        horizontal=True,
    )

    if golden_source == "Upload file":
        uploaded = st.file_uploader(
            "Upload JSON or CSV golden dataset",
            type=["json", "csv"],
            accept_multiple_files=False,
            help="JSON: [{\"input\": ..., \"expected_output\": ...}, ...] | CSV: input,expected_output",
        )
        if uploaded is not None:
            from llm_eval_ui._file_parser import parse_golden_upload
            try:
                golden_cases = parse_golden_upload(uploaded)
                st.success(f"Loaded {len(golden_cases)} cases from {uploaded.name}.")
            except Exception as e:
                error_panel(e)

    else:
        # Select from saved datasets
        try:
            from llm_eval_ui.dao_cache import get_dao

            dao = get_dao(settings.db_path)
            datasets = dao.list_golden_datasets()
            if datasets:
                options = {f"{name} ({count} cases)": ds_id for ds_id, name, count, _ in datasets}
                selected_label = st.selectbox("Select Dataset", options=list(options.keys()))
                if selected_label:
                    selected_id = options[selected_label]
                    result = dao.get_golden_dataset(selected_id)
                    if result:
                        _, _, golden_cases = result
                        # V0.2-F3: Capture the saved dataset ID for FK linkage
                        golden_dataset_id_selected = selected_id
                        st.caption(f"Loaded {len(golden_cases)} cases.")
            else:
                st.info("No saved datasets. Upload a file above or go to Golden Datasets page.")
        except Exception as e:
            error_panel(e)

# ---------------------------------------------------------------------------
# Run button
# ---------------------------------------------------------------------------

st.markdown("---")
run_clicked = st.button("Run Evaluation", type="primary")

if run_clicked:
    if not prompt.strip():
        st.error("Prompt must not be empty.")
    elif not output.strip():
        st.error("LLM Output must not be empty.")
    elif not model_name.strip():
        st.error("Model name must not be empty.")
    elif mode == "Golden" and not golden_cases:
        st.error("Golden mode requires a dataset. Upload a file or select a saved dataset.")
    else:
        from llm_eval.types import EvalInput, EvalMode, GoldenCase

        eval_mode = EvalMode.JUDGE if mode == "Judge" else EvalMode.GOLDEN
        cases = golden_cases if mode == "Golden" else None

        eval_input = EvalInput(
            prompt=prompt.strip(),
            output=output.strip(),
            model=model_name.strip(),
            mode=eval_mode,
            golden_dataset=cases,
            # V0.2-F3: Pass saved dataset ID so the FK column is populated in DB.
            # None when mode=JUDGE or when dataset was uploaded inline (not saved).
            golden_dataset_id=golden_dataset_id_selected if mode == "Golden" else None,
            eval_criteria=eval_criteria or None,
            threshold=threshold,
        )

        try:
            cfg = build_eval_config(settings)

            # UX-must-have-4: st.status for progress tracking
            with st.status("Running evaluation...", expanded=True) as status_widget:
                st.write("Creating eval session...")
                from llm_eval.runner import run_eval
                st.write("Awaiting judge response...")
                result = run_eval(eval_input, config=cfg)
                st.write("Persisting result...")
                status_widget.update(label="Evaluation complete!", state="complete")

            st.session_state["current_eval_result"] = result

        except Exception as e:
            error_panel(e)

# ---------------------------------------------------------------------------
# Display result
# ---------------------------------------------------------------------------

if st.session_state.get("current_eval_result") is not None:
    st.markdown("---")
    st.subheader("Result")
    eval_result_card(st.session_state["current_eval_result"])
