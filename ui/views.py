"""Editorial telemetry views for SwiftShip Recon.

Preserves 100% of existing backend queries, Decimal math, filtering,
drill-down, simulation, quarantine management, and diagnosis grounding.
"""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from src.config import ReconciliationConfig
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
    rank_top_fixes,
)
from src.quarantine_manager import (
    QUARANTINE_STATUSES,
    explain_failure_reason,
    get_audit_log,
    is_eligible_for_reprocess,
    list_quarantine_records,
    reject_quarantine_record,
    reprocess_quarantine_record,
)
from src.security import (
    AuthorizationError,
    format_safe_error,
    get_app_env,
    get_configured_admin_token,
    require_admin,
)
from src.simulator import (
    SCENARIO_DESCRIPTIONS,
    get_simulation_log,
    reset_simulation,
    run_simulation,
)
from ui.components import (
    render_fix_row,
    render_section_header,
    render_status_kv,
    render_telemetry_kpis,
)
from ui.theme import ThemeTokens, apply_plotly_theme


def render_kpi_section(db_path: Path) -> None:
    """Render full-width editorial telemetry KPI strip + disjoint buckets."""
    summary = compute_financial_summary(db_path)
    render_telemetry_kpis(
        gross_exposure=f"${summary.gross_exposure_usd:,.2f}",
        sla_rate=f"{summary.sla_breach_rate_pct:.2f}%",
        sla_meta=f"{summary.sla_breach_orders} / {summary.active_non_cancelled_orders} active orders",
        overcharges=f"${summary.recoverable_overcharges_usd:,.2f}",
        overcharges_meta=f"{summary.overcharge_count} flags · deduplicated / invoice",
        quarantined=f"{summary.total_quarantined:02d}",
        buckets=[
            ("Recoverable Overcharges", f"${summary.recoverable_overcharges_usd:,.2f}"),
            ("Potential SLA Penalties (Synthetic)", f"${summary.potential_sla_penalties_usd:,.2f}"),
            ("Customer Refund Claims", f"${summary.customer_refund_claims_usd:,.2f}"),
            ("Orphan Invoice Exposure", f"${summary.orphan_invoice_exposure_usd:,.2f}"),
        ],
    )
    st.caption(
        "Disjoint exposure buckets prevent double-counting. FX rates, 2% tolerance, and SLA "
        "penalty schedules are configurable synthetic assumptions — not contractual terms."
    )


def render_charts_and_top_fixes(db_path: Path, tokens: ThemeTokens) -> None:
    """Render editorial Plotly telemetry charts and ranked Top 3 fixes."""
    render_section_header(
        "01",
        "EXPOSURE TELEMETRY",
        "CATEGORY & ERP CARRIER ATTRIBUTION",
    )
    left, right = st.columns(2, gap="large")

    by_type = breakdown_by_exception_type(db_path)
    with left:
        st.caption("BY EXCEPTION CATEGORY")
        if by_type.empty:
            st.info("No exceptions found.")
        else:
            by_type = by_type.copy()
            by_type["label"] = by_type["impact_float"].apply(lambda v: f"${v:,.0f}")
            fig_type = px.bar(
                by_type,
                x="category",
                y="impact_float",
                text="label",
                color="category",
                color_discrete_sequence=list(tokens.chart_palette),
                labels={"category": "", "impact_float": ""},
            )
            apply_plotly_theme(fig_type, tokens)
            st.plotly_chart(fig_type, use_container_width=True)

    by_carrier = breakdown_by_carrier(db_path)
    with right:
        st.caption("BY CARRIER (ERP AUTHORITATIVE)")
        if by_carrier.empty:
            st.info("No exceptions found.")
        else:
            by_carrier = by_carrier.copy()
            by_carrier["label"] = by_carrier["impact_float"].apply(lambda v: f"${v:,.0f}")
            fig_carrier = px.bar(
                by_carrier,
                x="carrier_code",
                y="impact_float",
                text="label",
                color="carrier_code",
                color_discrete_sequence=list(tokens.chart_palette),
                labels={"carrier_code": "", "impact_float": ""},
            )
            apply_plotly_theme(fig_carrier, tokens)
            st.plotly_chart(fig_carrier, use_container_width=True)

    render_section_header(
        "02",
        "TOP 3 FIXES",
        "DEDUPLICATED SQLITE PRIORITY RANKING",
    )
    top_fixes = rank_top_fixes(db_path, top_n=3)
    fix_cols = st.columns(3, gap="large")
    for idx, (col, fix) in enumerate(zip(fix_cols, top_fixes), start=1):
        with col:
            render_fix_row(
                rank=idx,
                title=str(fix["fix_title"]),
                value_usd=f"${fix['estimated_value_usd']:,.2f}",
                record_count=int(fix["record_count"]),
                description=str(fix["description"]),
            )


def render_exception_explorer(db_path: Path) -> None:
    """Filterable reconciliation ledger with side-by-side source drill-down."""
    render_section_header(
        "01",
        "RECONCILIATION LEDGER",
        "FILTER BY CARRIER, TIER & EXCEPTION TYPE",
    )
    df = load_exceptions_dataframe(db_path)
    if df.empty:
        st.info("No exceptions to display.")
        return

    f1, f2, f3 = st.columns(3, gap="medium")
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

    st.caption(f"SHOWING {len(filtered)} OF {len(df)} EXCEPTIONS")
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
    display_df = display_df.rename(
        columns={
            "exception_id": "Exception ID",
            "category": "Category",
            "subcategory": "Subcategory",
            "severity": "Severity",
            "order_id": "Order ID",
            "carrier_code": "Carrier",
            "customer_tier": "Tier",
            "financial_impact_usd": "Exposure (USD)",
            "rule_id": "Rule",
        }
    )
    st.dataframe(display_df, use_container_width=True, hide_index=True)

    render_section_header(
        "02",
        "SOURCE DRILL-DOWN",
        "ERP · TRACKING · BILLING SIDE BY SIDE",
    )
    labels = {
        row["exception_id"]: (
            f"{row['exception_id']}  |  {row['category']}  |  {row['order_id'] or 'NO_ORDER'}  "
            f"|  ${row['financial_impact_usd']:,.2f}"
        )
        for _, row in filtered.iterrows()
    }
    selected_id = st.selectbox(
        "Select exception record",
        options=list(labels.keys()),
        format_func=lambda k: labels[k],
    )
    selected_row = filtered[filtered["exception_id"] == selected_id].iloc[0]
    st.info(
        f"**Rule `{selected_row['rule_id']}`:** {selected_row['explanation']}\n\n"
        f"**Source IDs:** `{', '.join(selected_row['source_record_ids'])}`"
    )

    evidence = get_side_by_side_evidence(
        db_path,
        order_id=selected_row["order_id"],
        invoice_id=selected_row["invoice_id"],
    )

    col_erp, col_trk, col_inv = st.columns(3, gap="medium")
    with col_erp:
        st.caption("ERP ORDER (AUTHORITATIVE)")
        if evidence["order"]:
            st.json(evidence["order"])
        else:
            st.warning("No matching normalized ERP order.")
        if evidence["quarantine_matches"]:
            st.error("Quarantined Source Matches")
            st.json(evidence["quarantine_matches"])

    with col_trk:
        st.caption("TRACKING EVENTS (EVENT TIME)")
        if evidence["tracking_events"]:
            st.dataframe(
                pd.DataFrame(evidence["tracking_events"])[
                    ["event_id", "event_status", "event_timestamp", "location", "is_out_of_order"]
                ].rename(
                    columns={
                        "event_id": "Event ID",
                        "event_status": "Status",
                        "event_timestamp": "Timestamp (UTC)",
                        "location": "Location",
                        "is_out_of_order": "Out of Order",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.caption("No tracking events linked to this order.")

    with col_inv:
        st.caption("BILLING LEDGER")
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
                ].rename(
                    columns={
                        "invoice_number": "Invoice",
                        "record_type": "Type",
                        "billed_amount_raw": "Raw Amount",
                        "currency": "Currency",
                        "billed_amount_usd": "USD",
                        "invoice_status": "Status",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.caption("No billing records linked to this order.")


def render_dirty_data_simulator(config: ReconciliationConfig, admin_token: str | None) -> None:
    """Interactive Dirty Data Feed Simulator gated by admin token verification."""
    render_section_header(
        "01",
        "DIRTY FEED SIMULATOR",
        "REAL PIPELINE · DETERMINISTIC SEED",
    )

    admin_configured = bool(get_configured_admin_token())
    if not admin_configured:
        st.warning(
            "Administrative controls are locked because `SWIFTSHIP_ADMIN_TOKEN` is not configured "
            "in environment variables or Streamlit secrets (fail-closed default)."
        )

    scenario_names = list(SCENARIO_DESCRIPTIONS.keys())
    with st.form("simulate_dirty_feed_form"):
        selected_scenario = st.selectbox(
            "Simulation scenario",
            options=scenario_names,
            format_func=lambda k: f"{k} — {SCENARIO_DESCRIPTIONS[k]}",
        )
        run_clicked = st.form_submit_button("Run Scenario", disabled=not admin_configured)

    if run_clicked:
        try:
            require_admin(admin_token, "Simulate Dirty Data Feed")
            result = run_simulation(config, selected_scenario, actor="admin")
            if result["idempotent_replay"]:
                st.info(
                    f"Idempotent replay detected for `{result['scenario_name']}`: "
                    "0 new normalized rows, 0 new quarantine entries, 0 new exceptions."
                )
            else:
                st.success(
                    f"Simulation `{result['scenario_name']}` completed: "
                    f"submitted={result['records_submitted']}, "
                    f"new_orders={result['orders_normalized_new']}, "
                    f"new_events={result['events_normalized_new']}, "
                    f"new_invoices={result['invoices_normalized_new']}, "
                    f"quarantined={result['quarantined_new']}, "
                    f"new_exceptions={result['exceptions_new']}."
                )
            st.rerun()
        except AuthorizationError as exc:
            st.error(format_safe_error(exc, "simulation authorization"))
        except Exception as exc:
            st.error(format_safe_error(exc, "simulation execution"))

    render_section_header(
        "02",
        "RESET ISOLATION",
        "SIMULATED ROWS ONLY · SEED UNTOUCHED",
    )
    with st.form("reset_simulation_form"):
        confirm_reset = st.checkbox(
            "Confirm removal of SIMULATED records only (original SEED data will be preserved)."
        )
        reset_clicked = st.form_submit_button("Reset Simulation", disabled=not admin_configured)

    if reset_clicked:
        if not confirm_reset:
            st.warning("Please check the confirmation box before resetting simulation data.")
        else:
            try:
                require_admin(admin_token, "Reset Simulation")
                deleted = reset_simulation(config, actor="admin")
                st.success(f"Removed {sum(deleted.values())} simulated record(s). Seed data untouched.")
                st.rerun()
            except AuthorizationError as exc:
                st.error(format_safe_error(exc, "reset authorization"))
            except Exception as exc:
                st.error(format_safe_error(exc, "simulation reset"))

    render_section_header("03", "ACTIVITY LOG")
    sim_df = get_simulation_log(config.db_path)
    if sim_df.empty:
        st.caption("No simulations have been executed yet.")
    else:
        st.dataframe(sim_df, use_container_width=True, hide_index=True)


def render_quarantine_management(config: ReconciliationConfig, admin_token: str | None) -> None:
    """Dedicated Quarantine Management page with safe correction & reprocessing."""
    render_section_header(
        "01",
        "QUARANTINE QUEUE",
        "IMMUTABLE RAW PAYLOADS · SAFE REPROCESSING",
    )

    f1, f2, f3 = st.columns(3, gap="medium")
    src_filter = f1.selectbox("Source System", ["ALL", "erp_orders", "tracking_events", "invoices"])
    status_filter = f2.selectbox("Processing Status", ["ALL", *QUARANTINE_STATUSES])
    search_term = f3.text_input("Search (ID, reason, or payload)", "")

    qdf = list_quarantine_records(
        config.db_path,
        source_table=src_filter,
        status=status_filter,
        search=search_term,
    )
    if qdf.empty:
        st.info("No quarantined records match the current filters.")
        return

    st.dataframe(
        qdf[
            [
                "quarantine_id",
                "source_table",
                "source_record_id",
                "failure_reason",
                "status",
                "data_origin",
                "quarantined_at",
            ]
        ].rename(
            columns={
                "quarantine_id": "Quarantine ID",
                "source_table": "Source",
                "source_record_id": "Source Record ID",
                "failure_reason": "Failure Reason",
                "status": "Status",
                "data_origin": "Origin",
                "quarantined_at": "Detected (UTC)",
            }
        ),
        use_container_width=True,
        hide_index=True,
    )

    selected_qid = st.selectbox(
        "Select quarantine record",
        options=qdf["quarantine_id"].tolist(),
    )
    row = qdf[qdf["quarantine_id"] == selected_qid].iloc[0]

    st.info(
        f"**Failure Reason:** `{row['failure_reason']}`\n\n"
        f"**Explanation:** {explain_failure_reason(str(row['failure_reason']))}\n\n"
        f"**Status:** `{row['status']}`  |  **Origin:** `{row['data_origin']}`"
    )

    p1, p2 = st.columns(2, gap="medium")
    with p1:
        st.caption("ORIGINAL PAYLOAD (IMMUTABLE)")
        try:
            st.json(json.loads(str(row["raw_payload"])))
        except json.JSONDecodeError:
            st.code(str(row["raw_payload"]), language="text")
    with p2:
        st.caption("CORRECTED PAYLOAD")
        if row["corrected_payload"]:
            try:
                st.json(json.loads(str(row["corrected_payload"])))
            except json.JSONDecodeError:
                st.code(str(row["corrected_payload"]), language="text")
        else:
            st.caption("No correction submitted yet.")

    admin_configured = bool(get_configured_admin_token())
    eligible = is_eligible_for_reprocess(str(row["failure_reason"]), str(row["status"]))

    if not admin_configured:
        st.warning(
            "Reprocessing and rejection actions are locked because `SWIFTSHIP_ADMIN_TOKEN` is not configured."
        )
    elif row["status"] == "Reprocessed":
        st.success("This record has already been reprocessed and cannot be processed again.")
    else:
        if eligible:
            render_section_header("02", "CORRECT & REPROCESS")
            with st.form(f"reprocess_form_{selected_qid}"):
                edited_json = st.text_area(
                    "Corrected JSON payload (internal fields are forbidden)",
                    value=str(row["raw_payload"]),
                    height=220,
                )
                note = st.text_input("Operator note", value="Corrected and validated via Quarantine UI")
                reprocess_clicked = st.form_submit_button("Validate & Reprocess")

            if reprocess_clicked:
                try:
                    require_admin(admin_token, "Reprocess Quarantine Record")
                    parsed_payload = json.loads(edited_json)
                    res = reprocess_quarantine_record(
                        config,
                        str(selected_qid),
                        parsed_payload,
                        actor="admin",
                        note=note,
                    )
                    st.success(
                        f"Reprocessed `{res['quarantine_id']}` into `{res['source_table']}` "
                        f"as `{res['normalized_id']}`."
                    )
                    st.rerun()
                except AuthorizationError as exc:
                    st.error(format_safe_error(exc, "quarantine authorization"))
                except Exception as exc:
                    st.error(format_safe_error(exc, "quarantine reprocessing"))
        else:
            st.caption("Exact duplicate records are preserved for audit traceability and are not reprocessed.")

        if row["status"] != "Rejected":
            with st.form(f"reject_form_{selected_qid}"):
                reject_note = st.text_input("Rejection reason", value="Confirmed non-recoverable record")
                reject_clicked = st.form_submit_button("Mark as Rejected")
            if reject_clicked:
                try:
                    require_admin(admin_token, "Reject Quarantine Record")
                    reject_quarantine_record(config, str(selected_qid), reject_note, actor="admin")
                    st.success(f"Marked `{selected_qid}` as Rejected.")
                    st.rerun()
                except AuthorizationError as exc:
                    st.error(format_safe_error(exc, "quarantine rejection authorization"))
                except Exception as exc:
                    st.error(format_safe_error(exc, "quarantine rejection"))


def render_diagnosis_and_emails(db_path: Path) -> None:
    """Render Part C deterministic root causes, 2 emails, and grounding check."""
    render_section_header(
        "01",
        "ROOT-CAUSE BRIEF",
        "TOP 3 EXCEPTIONS · SQLITE GROUNDED",
    )
    causes = generate_top_3_root_causes(db_path)
    for idx, cause in enumerate(causes, start=1):
        check = verify_text_against_db(db_path, cause["narrative"])
        badge = "VERIFIED" if check.is_grounded else "MISMATCH"
        with st.expander(
            f"0{idx}  //  {cause['order_id']}  //  {cause['category']}  //  ${Decimal(cause['impact_usd']):,.2f}  [{badge}]",
            expanded=(idx == 1),
        ):
            st.write(cause["narrative"])
            st.caption(
                f"GROUNDING — ORDERS: {len(check.checked_order_ids)}  ·  "
                f"INVOICES: {len(check.checked_invoice_numbers)}  ·  "
                f"AMOUNTS: {len(check.checked_amounts)}  ·  PASSED: {check.is_grounded}"
            )

    render_section_header(
        "02",
        "DISPATCH COMMS",
        "NO LLM · CODE-VERIFIED IDS & TOTALS",
    )
    emails = generate_customer_and_carrier_emails(db_path)
    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.caption("CARRIER DISPUTE NOTICE")
        chk1 = verify_text_against_db(db_path, emails["carrier_dispute_email"])
        st.caption(f"DB GROUNDING VERIFIED: `{chk1.is_grounded}`")
        st.text_area("Carrier email", emails["carrier_dispute_email"], height=300, key="carrier_email")
    with c2:
        st.caption("CUSTOMER UPDATE")
        chk2 = verify_text_against_db(db_path, emails["customer_update_email"])
        st.caption(f"DB GROUNDING VERIFIED: `{chk2.is_grounded}`")
        st.text_area("Customer email", emails["customer_update_email"], height=300, key="customer_email")


def render_audit_and_health(config: ReconciliationConfig) -> None:
    """Render system health indicators and immutable operator audit log."""
    render_section_header(
        "01",
        "SYSTEM STATUS",
        "NO CREDENTIALS OR PATHS EXPOSED",
    )
    env = get_app_env()
    admin_configured = bool(get_configured_admin_token())
    db_ok = config.db_path.exists()

    h1, h2, h3, h4 = st.columns(4, gap="medium")
    with h1:
        render_status_kv("ENVIRONMENT", env.upper())
    with h2:
        render_status_kv("DATABASE", "READY" if db_ok else "MISSING")
    with h3:
        render_status_kv("ADMIN GATE", "CONFIGURED" if admin_configured else "LOCKED")
    with h4:
        render_status_kv("STORAGE", "SQLITE WAL (EPHEMERAL)")

    st.caption(
        "SQLite storage on ephemeral hosts like Streamlit Community Cloud resets on container restart. "
        "For durable production storage, migrate to an external managed database."
    )

    render_section_header("02", "AUDIT LOG", "IMMUTABLE OPERATOR ACTIONS")
    audit_df = get_audit_log(config.db_path)
    if audit_df.empty:
        st.caption("No privileged operator actions recorded yet.")
    else:
        st.dataframe(audit_df, use_container_width=True, hide_index=True)
