"""Streamlit front end for the synthetic banking IDP prototype.
Place this file beside idp.py. Local parser only; no cloud calls.
"""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import streamlit as st
from idp import FIELDS, LABELS, MAX_BYTES, export, review, run

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="Banking IDP", page_icon="🏦", layout="wide")
if "documents" not in st.session_state:
    st.session_state.documents = []
if "sources" not in st.session_state:
    st.session_state.sources = {}

st.title("Banking Intelligence | IDP")
st.caption("Local document processing • Schema validation • Human review • Audit history")
st.info("Portfolio prototype: use synthetic invoices only. The local extractor is rule-based, not a live LLM. Review records are kept in this browser session; download them before closing or refreshing the session. Existing CLI output files are not modified.")

with st.sidebar:
    st.header("Document intake")
    uploads = st.file_uploader("Upload synthetic PDF invoices", type=["pdf"], accept_multiple_files=True)
    samples = st.button("Process six sample PDFs", use_container_width=True)
    process = st.button("Process uploaded PDFs", disabled=not uploads, use_container_width=True)
    st.caption("Maximum 5 MB and 5 pages per document; up to 20 uploads per batch. Processing adds new filenames without replacing existing reviews.")
    st.divider()
    clear = st.checkbox("I have downloaded my review records")
    if st.button("Clear session", disabled=not clear):
        st.session_state.documents = []
        st.session_state.sources = {}
        st.rerun()

if samples or process:
    inputs = [(p.name, p.read_bytes()) for p in sorted((ROOT / "samples").glob("*.pdf"))] if samples else [(u.name, u.getvalue()) for u in uploads]
    if len(inputs) > 20:
        st.error("Select no more than 20 documents per batch.")
    elif not inputs:
        st.error("No PDFs found. Check that the samples folder is beside app.py.")
    else:
        existing = {r["file"] for r in st.session_state.documents}
        added = 0
        with TemporaryDirectory() as temp, st.spinner("Processing documents..."):
            for original_name, data in inputs:
                name = Path(original_name.replace('\\', '/')).name
                if name in existing:
                    st.warning(f"Skipped duplicate filename: {name}. Existing review preserved.")
                    continue
                if not name.lower().endswith('.pdf') or len(data) > MAX_BYTES:
                    st.warning(f"Skipped {name}: only PDFs up to 5 MB are accepted.")
                    continue
                path = Path(temp) / name
                path.write_bytes(data)
                result = run(path, backend="local", engine="local")
                st.session_state.documents.append(result)
                st.session_state.sources[name] = data
                existing.add(name)
                added += 1
        st.success(f"Processed {added} new document(s).")

results = st.session_state.documents
statuses = ["validated", "needs_review", "reviewed_approved", "rejected"]
counts = {s: sum(r["status"] == s for r in results) for s in statuses}
for col, label, count in zip(st.columns(5), ["Documents", "Validated", "Needs review", "Reviewed & approved", "Rejected"], [len(results)] + list(counts.values())):
    col.metric(label, count)

if not results:
    st.warning("Choose Process six sample PDFs in the sidebar to begin.")
    st.stop()

queue, dashboard, history, reports = st.tabs(["Review queue", "Dashboard", "Audit history", "Export reports"])
with queue:
    pending = [r for r in results if r["status"] == "needs_review"]
    if not pending:
        st.success("No documents are awaiting review.")
    else:
        filename = st.selectbox("Select a document", [r["file"] for r in pending])
        item = next(r for r in pending if r["file"] == filename)
        st.subheader("Validation issues")
        for issue in item.get("issues", []):
            st.warning(issue)
        source = st.session_state.sources.get(filename)
        if source is not None:
            st.download_button("Open original PDF (download)", source, file_name=filename, mime="application/pdf", key="source_"+filename)
        blocked = any(any(marker in issue for marker in ("prompt injection", "Ingestion failed", "limit exceeded", "No searchable text")) for issue in item.get("issues", []))
        if blocked:
            st.error("Security or ingestion block: approval is disabled. Reject and request a clean document.")
        st.caption("Check every field against the original invoice or an independently verified correction. Do not guess missing values.")
        candidate = item.get("record") or item.get("candidate") or {}
        with st.form("review_"+filename):
            values = {}
            if not blocked:
                st.subheader("Invoice fields")
                a,b = st.columns(2)
                for i,key in enumerate(FIELDS):
                    raw = candidate.get(key)
                    with (a if i % 2 == 0 else b):
                        values[key] = st.text_input(LABELS[key], value="" if raw is None else str(raw), key=f"{filename}_{key}")
            reviewer = st.text_input("Reviewer name")
            reason = st.text_area("Review reason / source of verification")
            confirmed = st.checkbox("I verified the corrected invoice fields against a trusted source") if not blocked else False
            a,b = st.columns(2)
            approve = a.form_submit_button("Validate & approve", disabled=blocked)
            reject = b.form_submit_button("Reject document")
        if approve or reject:
            if approve and not confirmed:
                st.error("Confirm that the corrected data has been verified before approving.")
            else:
                try:
                    updated = review(item, "approve" if approve else "reject", reviewer, reason, values if approve else None)
                except (ValueError, TypeError) as exc:
                    st.error(f"Review not saved: {exc}")
                else:
                    index = next(i for i,r in enumerate(results) if r["file"] == filename)
                    results[index] = updated
                    st.session_state.notice = f"{filename}: {updated['status']}"
                    st.rerun()
    if notice := st.session_state.pop("notice", None):
        st.success(notice)

with dashboard:
    st.subheader("Document status")
    st.bar_chart([{"Status": s, "Documents": counts[s]} for s in statuses], x="Status", y="Documents")
    st.dataframe([{"Document": r["file"], "Status": r["status"], "Issues": "; ".join(r.get("issues", []))} for r in results], use_container_width=True, hide_index=True)
    st.subheader("Accepted invoice records")
    accepted = [{**r["record"], "source": r["file"], "status": r["status"]} for r in results if r["status"] in ("validated", "reviewed_approved")]
    if accepted:
        st.dataframe(accepted, use_container_width=True, hide_index=True)
    else:
        st.caption("No accepted records yet.")

with history:
    st.subheader("Local audit events")
    st.caption("Illustrative audit trail; not authenticated or tamper-resistant.")
    st.dataframe([{"Document": r["file"], **event} for r in results for event in r.get("audit", [])], use_container_width=True, hide_index=True)

with reports:
    st.subheader("Download current results")
    st.caption("Exports reflect the latest review decisions. They are separate from the CLI outputs folder.")
    with TemporaryDirectory() as temp:
        target = Path(temp) / "invoices.xlsx"
        export(results, target)
        excel = target.read_bytes()
    st.download_button("Download Excel report", excel, file_name="invoices.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    st.download_button("Download JSON results and audit trail", json.dumps(results, indent=2, ensure_ascii=False).encode("utf-8"), file_name="results.json", mime="application/json")
