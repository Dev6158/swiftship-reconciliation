"""Modular Streamlit views for SwiftShip Recon.

All numbers, charts, and tables are derived dynamically from SQLite via
``src.finance`` and ``src.diagnosis``. No KPIs are hardcoded.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from src.diagnosis import (
    generate_customer_and_carrier_emails,
    generate_top_3_root_causes,
    verify_text_against_db,
)
from src.finance import (
    breakdown_by_carrier,
    breakdown_by_exception_type,
    compute_financial_summary,
    get_side_by_side_evidence,
    load_exceptions_dataframe,
    load_quarantine_dataframe,
    rank_top_fixes,
)


def render_kpi_header(db_path: Path) -> None:
    """Render dynamic top-level KPIs and separated exposure buckets."""
    summary = compute_financial_summary(db_path)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Gross Exposure (Disjoint USD)", f"${summary.gross_exposure_usd:,.2f}")
    c2.metric(
        "SLA Breach Rate",
        f"{summary.sla_breach_rate_pct:.2f}%",
        help=f"{summary.sla_breach_orders} of {summary.active_non_cancelled_orders} non-cancelled orders",
    )
    c3.metric(
        "Overcharges Found",
        f"${summary.recoverable_overcharges_usd:,.2f}",
        help=f"{summary.overcharge_count} billing exception records (deduplicated per invoice)",
    )
    c4.metric("Quarantined Records", str(summary.total_quarantined))

    st.caption(
        "Exposure buckets are disjoint (no double-counting) and use **synthetic assumptions** "
        "for FX rates, 2% billing tolerance, and SLA penalties (not contractual rates)."
    )
    b1, b2, b3, b4 = st.columns(4)
    b1.metric("Recoverable Overcharges", f"${summary.recoverable_overcharges_usd:,.2f}")
    b2.metric("Potential SLA Penalties", f"${summary.potential_sla_penalties_usd:,.2f}")
    b3.metric("Customer Refund Claims", f"${summary.customer_refund_claims_usd:,.2f}")
    b4.metric("Orphan Invoice Exposure", f"${summary.orphan_invoice_exposure_usd:,.2f}")


def render_charts_and_top_fixes(db_path: Path) -> None:
    """Render Plotly breakdowns by exception type and carrier + Top 3 ranked fixes."""
    left, right = st.columns(2)

    by_type = breakdown_by_exception_type(db_path)
    with left:
        st.subheader("Dollar Impact by Exception Type")
        if by_type.empty:
            st.info("No exceptions found.")
        else:
            fig_type = px.bar(
                by_type,
                x="category",
                y="impact_float",
                text="impact_usd",
                color="category",
                labels={"category": "Exception Type", "impact_float": "USD Impact"},
            )
            fig_type.update_layout(showlegend=False, margin=dict(t=20, b=20))
            st.plotly_chart(fig_type, use_container_width=True)

    by_carrier = breakdown_by_carrier(db_path)
    with right:
        st.subheader("Dollar Impact by Carrier (from ERP)")
        if by_carrier.empty:
            st.info("No exceptions found.")
        else:
            fig_carrier = px.bar(
                by_carrier,
                x="carrier_code",
                y="impact_float",
                text="impact_usd",
                color="carrier_code",
                labels={"carrier_code": "Carrier (ERP)", "impact_float": "USD Impact"},
            )
            fig_carrier.update_layout(showlegend=False, margin=dict(t=20, b=20))
            st.plotly_chart(fig_carrier, use_container_width=True)

    st.subheader("Top 3 Fixes Ranked by Dollar Value")
    top_fixes = rank_top_fixes(db_path, top_n=3)
    fix_cols = st.columns(3)
    for idx, (col, fix) in enumerate(zip(fix_cols, top_fixes), start=1):
        with col:
            st.markdown(f"**#{idx} — {fix['fix_title']}**")
            st.metric("Estimated Value (USD)", f"${fix['estimated_value_usd']:,.2f}")
            st.caption(f"Affected records: {fix['record_count']} — {fix['description']}")


def render_exception_explorer(db_path: Path) -> None:
    """Filterable exceptions table with side-by-side ERP/tracking/invoice view."""
    st.subheader("Exception Explorer")
    df = load_exceptions_dataframe(db_path)
    if df.empty:
        st.info("No exceptions to display.")
        return

    f1, f2, f3 = st.columns(3)
    carriers = sorted(df["carrier_code"].unique().tolist())
    tiers = sorted(df["customer_tier"].unique().tolist())
    categories = sorted(df["category"].unique().tolist())

    sel_carriers = f1.multiselect("Carrier (ERP)", carriers, default=carriers)
    sel_tiers = f2.multiselect("Customer Tier", tiers, default=tiers)
    sel_cats = f3.multiselect("Exception Type", categories, default=categories)

    filtered = df[
        df["carrier_code"].isin(sel_carriers)
        & df["customer_tier"].isin(sel_tiers)
        & df["category"].isin(sel_cats)
    ].copy()

    st.write(f"Showing **{len(filtered)}** of **{len(df)}** exceptions.")
    if filtered.empty:
        st.warning("No exceptions match the selected filters.")
        return

    display_df = filtered[
        [
            "exception_id",
            "category",
            "subcategory",
            "severity",
            "order_id",
            "carrier_code",
            "customer_tier",
            "financial_impact_usd",
            "rule_id",
        ]
    ].copy()
    display_df["financial_impact_usd"] = display_df["financial_impact_usd"].apply(
        lambda v: f"${Decimal(str(v)):,.2f}"
    )
    st.dataframe(display_df, use_container_width=True, hide_index=True)

    st.markdown("#### Side-by-Side Source Record Inspection")
    labels = {
        row["exception_id"]: (
            f"{row['exception_id']} | {row['category']} | {row['order_id'] or 'NO_ORDER'} "
            f"| ${row['financial_impact_usd']:,.2f}"
        )
        for _, row in filtered.iterrows()
    }
    selected_id = st.selectbox(
        "Select an exception to inspect ERP, tracking, and billing records side by side",
        options=list(labels.keys()),
        format_func=lambda k: labels[k],
    )
    selected_row = filtered[filtered["exception_id"] == selected_id].iloc[0]
    st.info(
        f"**Rule `{selected_row['rule_id']}`:** {selected_row['explanation']}\n\n"
        f"**Source Record IDs:** `{', '.join(selected_row['source_record_ids'])}`"
    )

    evidence = get_side_by_side_evidence(
        db_path,
        order_id=selected_row["order_id"],
        invoice_id=selected_row["invoice_id"],
    )

    col_erp, col_trk, col_inv = st.columns(3)
    with col_erp:
        st.markdown("**ERP Order (Authoritative)**")
        if evidence["order"]:
            st.json(evidence["order"])
        else:
            st.warning("No matching normalized ERP order.")
        if evidence["quarantine_matches"]:
            st.error("Quarantined ERP/Source Matches:")
            st.json(evidence["quarantine_matches"])

    with col_trk:
        st.markdown("**Tracking Events (Ordered by Event Time)**")
        if evidence["tracking_events"]:
            st.dataframe(
                pd.DataFrame(evidence["tracking_events"])[
                    ["event_id", "event_status", "event_timestamp", "location", "is_out_of_order"]
                ],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.caption("No tracking events linked to this order.")

    with col_inv:
        st.markdown("**Billing Ledger Records**")
        if evidence["invoices"]:
            st.dataframe(
                pd.DataFrame(evidence["invoices"])[
                    [
                        "invoice_number",
                        "record_type",
                        "billed_amount_raw",
                        "currency",
                        "billed_amount_usd",
                        "invoice_status",
                    ]
                ],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.caption("No billing records linked to this order.")


def render_diagnosis_and_emails(db_path: Path) -> None:
    """Render Part C root causes, 2 ready-to-send emails, and grounding check."""
    st.subheader("Top 3 Root-Cause Diagnoses (Grounded in SQLite)")
    causes = generate_top_3_root_causes(db_path)
    for idx, cause in enumerate(causes, start=1):
        check = verify_text_against_db(db_path, cause["narrative"])
        badge = "VERIFIED" if check.is_grounded else "MISMATCH"
        with st.expander(
            f"#{idx} — {cause['order_id']} ({cause['category']} / ${Decimal(cause['impact_usd']):,.2f}) — [{badge}]",
            expanded=(idx == 1),
        ):
            st.write(cause["narrative"])
            st.caption(
                f"Grounding check: orders={len(check.checked_order_ids)}, "
                f"invoices={len(check.checked_invoice_numbers)}, "
                f"amounts={len(check.checked_amounts)}, grounded={check.is_grounded}"
            )

    st.subheader("Ready-to-Send Emails (No LLM — Code Grounded)")
    emails = generate_customer_and_carrier_emails(db_path)
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Carrier Dispute Notice**")
        chk1 = verify_text_against_db(db_path, emails["carrier_dispute_email"])
        st.caption(f"Database grounding verified: `{chk1.is_grounded}`")
        st.text_area("Carrier email", emails["carrier_dispute_email"], height=300, key="carrier_email")
    with c2:
        st.markdown("**Customer Update**")
        chk2 = verify_text_against_db(db_path, emails["customer_update_email"])
        st.caption(f"Database grounding verified: `{chk2.is_grounded}`")
        st.text_area("Customer email", emails["customer_update_email"], height=300, key="customer_email")


def render_quarantine_view(db_path: Path) -> None:
    """Read-only view of quarantined payloads and exact failure reasons."""
    st.subheader("Quarantine Audit Log (Read-Only)")
    qdf = load_quarantine_dataframe(db_path)
    if qdf.empty:
        st.success("No quarantined records.")
        return
    st.write(f"Total quarantined records preserved with original payloads: **{len(qdf)}**")
    st.dataframe(qdf, use_container_width=True, hide_index=True)
