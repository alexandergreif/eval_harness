"""
Shared EvalDAO cache for all Streamlit pages.

V0.2-F4: Consolidates @st.cache_resource get_dao into a single module so all
pages share the same cached EvalDAO instance per db_path. Previously, each page
defined its own local get_dao function decorated with @st.cache_resource,
creating N separate cache entries instead of one.

Usage in pages:
    from llm_eval_ui.dao_cache import get_dao
    dao = get_dao(settings.db_path)

Cache invalidation (e.g. after db_path changes in Configuration page):
    from llm_eval_ui.dao_cache import get_dao
    get_dao.clear()  # forces re-creation with the new db_path on next call

Single-user MVP only. EvalDAO is not thread-safe; the Streamlit server runs
pages sequentially for a single user session. Multi-user deployments would
need a per-session or per-thread DAO instead of a process-level cache.
"""
from __future__ import annotations

import streamlit as st

from llm_eval.persistence import EvalDAO


@st.cache_resource
def get_dao(db_path: str) -> EvalDAO:
    """Return a cached EvalDAO instance for the given db_path.

    The cache key is db_path. Calling get_dao.clear() invalidates all cached
    instances (e.g. after the user changes the DB path in Configuration).
    """
    return EvalDAO(db_path=db_path)
