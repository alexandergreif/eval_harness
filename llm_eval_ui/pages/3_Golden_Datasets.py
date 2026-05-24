"""
Golden Datasets page — upload, view, and delete golden datasets.

UX-must-have-3: Setup guard.
UX-must-have-8: Edit flow = re-upload only. Read-only st.dataframe of cases.
                "Download as JSON" button.
V0.2-SEC-3: File upload validated via _file_parser.parse_golden_upload().
"""
from __future__ import annotations

import json

import streamlit as st

from llm_eval_ui.dao_cache import get_dao
from llm_eval_ui.state import init_session_state
from llm_eval_ui.widgets import error_panel, setup_guard

if "settings" not in st.session_state:
    init_session_state()

setup_guard()

settings = st.session_state["settings"]

dao = get_dao(settings.db_path)

st.title("Golden Datasets")
st.markdown("Upload, view, and manage golden datasets for Golden mode evaluation.")

# ---------------------------------------------------------------------------
# Upload section
# ---------------------------------------------------------------------------

st.header("Upload Dataset")

col_a, col_b = st.columns([3, 1])
with col_a:
    uploaded = st.file_uploader(
        "Upload JSON or CSV",
        type=["json", "csv"],
        accept_multiple_files=False,
        help=(
            "JSON: [{\"input\": \"...\", \"expected_output\": \"...\"}, ...] "
            "or CSV with 'input,expected_output' header."
        ),
    )
with col_b:
    dataset_name = st.text_input(
        "Dataset Name",
        placeholder="e.g. my-dataset-v1",
        help="Unique name for this dataset (case-sensitive).",
    )

if uploaded is not None and dataset_name.strip():
    if st.button("Save Dataset", type="primary"):
        from llm_eval_ui._file_parser import parse_golden_upload
        from llm_eval.exceptions import DuplicateDatasetNameError

        try:
            cases = parse_golden_upload(uploaded)
            dataset_id = dao.save_golden_dataset(name=dataset_name, cases=cases)
            st.success(f"Saved {len(cases)} cases as '{dataset_name}' (ID: {dataset_id}).")
            # Invalidate cache so list refreshes
            get_dao.clear()
        except DuplicateDatasetNameError:
            st.error(
                f"A dataset named '{dataset_name}' already exists. "
                "Choose a different name or delete the existing dataset first."
            )
        except ValueError as e:
            error_panel(e)
        except Exception as e:
            error_panel(e)
elif uploaded is not None and not dataset_name.strip():
    st.warning("Enter a dataset name before saving.")

# ---------------------------------------------------------------------------
# Dataset list
# ---------------------------------------------------------------------------

st.markdown("---")
st.header("Saved Datasets")

datasets = dao.list_golden_datasets()

if not datasets:
    st.info("No golden datasets saved yet. Upload one above.")
else:
    for ds_id, ds_name, case_count, created_at in datasets:
        with st.expander(f"{ds_name} — {case_count} cases (uploaded {created_at[:10]})", expanded=False):

            # Fetch cases
            result = dao.get_golden_dataset(ds_id)
            if result is None:
                st.error("Dataset not found (may have been deleted).")
                continue

            _, _, cases = result

            # Read-only dataframe of cases (UX-must-have-8)
            import pandas as pd
            df = pd.DataFrame(
                [{"input": c.input, "expected_output": c.expected_output} for c in cases]
            )
            st.dataframe(df, use_container_width=True)

            col1, col2 = st.columns(2)
            with col1:
                # Download as JSON (UX-must-have-8)
                json_str = json.dumps(
                    [{"input": c.input, "expected_output": c.expected_output} for c in cases],
                    ensure_ascii=False,
                    indent=2,
                )
                st.download_button(
                    label="Download as JSON",
                    data=json_str.encode("utf-8"),
                    file_name=f"{ds_name}.json",
                    mime="application/json",
                )
            with col2:
                # Delete button
                if st.button(f"Delete '{ds_name}'", key=f"delete_{ds_id}"):
                    deleted = dao.delete_golden_dataset(ds_id)
                    if deleted:
                        st.success(f"Deleted dataset '{ds_name}'.")
                        get_dao.clear()
                        st.rerun()
                    else:
                        st.error("Delete failed — dataset not found.")
