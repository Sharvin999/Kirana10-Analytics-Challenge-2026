#!/usr/bin/env python3
"""Kirana10 Analytics Challenge 2026 — Round 1 reproducible analysis.

Run:
    python Kirana10_Round1_Analysis.py --zip Kirana10_Round1_Dataset.zip

The script reads the six supplied CSVs directly from the ZIP, applies the
problem-statement cleaning rules, converts UTC timestamps to IST, corrects the
Pune POS amount-unit discontinuity identified in the supplied data, and prints
Part A answers plus supporting Part B diagnostics.

Dependencies: pandas, numpy (install with: python -m pip install pandas numpy)
"""
from __future__ import annotations

import argparse
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

IST = "Asia/Kolkata"
POS_STORES = {"P01", "P02", "P03"}
POS_CUTOVER = pd.Timestamp("2026-09-15", tz=IST)


def load_csvs(zip_path: Path) -> dict[str, pd.DataFrame]:
    required = {
        "orders.csv",
        "customers.csv",
        "stores.csv",
        "refunds.csv",
        "marketing_spend.csv",
        "app_sessions_daily.csv",
    }
    with zipfile.ZipFile(zip_path) as archive:
        members = {Path(name).name: name for name in archive.namelist() if name.lower().endswith(".csv")}
        missing = required - set(members)
        if missing:
            raise ValueError(f"Dataset ZIP is missing required CSVs: {sorted(missing)}")
        return {name: pd.read_csv(archive.open(members[name])) for name in required}


def money(x: float) -> float:
    return float(x)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", dest="zip_path", default="Kirana10_Round1_Dataset.zip",
                        help="Path to Kirana10_Round1_Dataset.zip")
    parser.add_argument("--out", dest="out_dir", default="kirana10_round1_outputs",
                        help="Directory for reproducible CSV outputs")
    args = parser.parse_args()

    zip_path = Path(args.zip_path)
    if not zip_path.exists():
        raise FileNotFoundError(f"Cannot find dataset ZIP: {zip_path.resolve()}")
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    data = load_csvs(zip_path)
    raw_orders = data["orders.csv"].copy()
    customers_raw = data["customers.csv"].copy()
    stores = data["stores.csv"].copy()
    refunds = data["refunds.csv"].copy()
    marketing = data["marketing_spend.csv"].copy()
    sessions = data["app_sessions_daily.csv"].copy()

    # Parse all timestamps as UTC, then convert to the business timezone (IST).
    raw_orders["order_ts_utc_dt"] = pd.to_datetime(raw_orders["order_ts_utc"], utc=True)
    raw_orders["order_ts_ist"] = raw_orders["order_ts_utc_dt"].dt.tz_convert(IST)
    customers_raw["signup_ts_ist"] = pd.to_datetime(customers_raw["signup_ts_utc"], utc=True).dt.tz_convert(IST)
    refunds["refund_ts_ist"] = pd.to_datetime(refunds["refund_ts_utc"], utc=True).dt.tz_convert(IST)
    raw_orders["order_month"] = raw_orders["order_ts_ist"].dt.strftime("%Y-%m")

    # Data audit found that P01-P03 record gmv/discount/delivery_fee in paise
    # from 15-Sep-2026 onward. Convert these order fields to rupees. Refunds
    # are already in rupees per the data-team note, so do NOT scale refunds.
    pos_mask_raw = raw_orders["store_id"].isin(POS_STORES) & (raw_orders["order_ts_ist"] >= POS_CUTOVER)
    raw_orders.loc[pos_mask_raw, ["gmv", "discount", "delivery_fee"]] = (
        raw_orders.loc[pos_mask_raw, ["gmv", "discount", "delivery_fee"]] / 100.0
    )

    # Dashboard reconciliation uses all raw placed rows (including duplicates,
    # QA and cancellations) to test what the displayed GMV appears to include.
    raw_dashboard = raw_orders.groupby("order_month").agg(
        raw_rows=("order_id", "size"), raw_gmv=("gmv", "sum")
    )

    # Problem-statement clean data: exact duplicate rows removed, QA accounts
    # removed, and non-business lab store S000 removed.
    orders = raw_orders.drop_duplicates().copy()
    rows_after_dedup = len(orders)
    qa_mask = orders["customer_id"].astype(str).str.startswith("QA")
    qa_rows_removed = int(qa_mask.sum())
    orders = orders.loc[~qa_mask].copy()
    s000_rows_removed = int(orders["store_id"].eq("S000").sum())
    orders = orders.loc[orders["store_id"].ne("S000")].copy()

    customers = customers_raw.loc[~customers_raw["customer_id"].astype(str).str.startswith("QA")].copy()
    refunds_by_order = refunds.groupby("order_id")["amount_inr"].sum()

    orders["order_month"] = orders["order_ts_ist"].dt.strftime("%Y-%m")
    orders["week_monday"] = (
        orders["order_ts_ist"].dt.normalize()
        - pd.to_timedelta(orders["order_ts_ist"].dt.weekday, unit="D")
    ).dt.date

    delivered = orders.loc[orders["status"].eq("delivered")].copy()
    delivered["refunds_inr"] = delivered["order_id"].map(refunds_by_order).fillna(0.0)
    delivered["net_revenue"] = delivered["gmv"] - delivered["discount"] + delivered["delivery_fee"]
    delivered["cogs"] = 0.76 * delivered["gmv"]
    delivered["rider_payout"] = 32.0 + 1.50 * delivered["delivered_minutes"]
    delivered["packaging"] = 6.0
    delivered["gateway"] = np.where(
        delivered["payment_method"].isin(["UPI", "card"]), 0.018 * delivered["net_revenue"], 0.0
    )
    delivered["cm"] = (
        delivered["net_revenue"] - delivered["cogs"] - delivered["rider_payout"]
        - delivered["packaging"] - delivered["gateway"] - delivered["refunds_inr"]
    )
    delivered["late"] = delivered["delivered_minutes"] > delivered["promised_minutes"] + 5

    # A1-A3 -----------------------------------------------------------------
    a1 = int(len(delivered))
    a2_exact = float(delivered.loc[delivered["order_month"].eq("2026-10"), "net_revenue"].sum())
    monthly_cm = delivered.groupby("order_month")["cm"].mean()
    a3_sep = float(monthly_cm.loc["2026-09"])
    a3_nov = float(monthly_cm.loc["2026-11"])

    # A4-A5: first and second clean delivered order per customer.
    ranked = delivered.sort_values(["customer_id", "order_ts_ist", "order_id"]).copy()
    ranked["delivered_order_rank"] = ranked.groupby("customer_id").cumcount() + 1
    first_orders = ranked.loc[ranked["delivered_order_rank"].eq(1)].copy()
    second_orders = ranked.loc[ranked["delivered_order_rank"].eq(2), ["customer_id", "order_ts_ist"]].rename(
        columns={"order_ts_ist": "second_order_ts_ist"}
    )
    cohort = first_orders.merge(second_orders, on="customer_id", how="left").merge(
        customers[["customer_id", "signup_ts_ist"]], on="customer_id", how="inner"
    )
    cohort["signup_after_apr1"] = cohort["signup_ts_ist"] >= pd.Timestamp("2026-04-01", tz=IST)
    cohort["first_month"] = cohort["order_ts_ist"].dt.strftime("%Y-%m")
    cohort["repeat_within_30d"] = (
        cohort["second_order_ts_ist"].notna()
        & ((cohort["second_order_ts_ist"] - cohort["order_ts_ist"]) <= pd.Timedelta(hours=720))
    )
    cohort["first_order_late"] = cohort["delivered_minutes"] > cohort["promised_minutes"] + 5

    a4_cohort = cohort.loc[
        cohort["signup_after_apr1"] & cohort["first_month"].eq("2026-07")
    ]
    a4_size = int(a4_cohort["customer_id"].nunique())
    a4_repeat_pct = float(a4_cohort["repeat_within_30d"].mean() * 100)

    a5_cohort = cohort.loc[
        cohort["signup_after_apr1"] & cohort["first_month"].between("2026-04", "2026-08")
    ]
    a5_rates = a5_cohort.groupby("first_order_late")["repeat_within_30d"].agg(["count", "sum", "mean"])
    a5_late_pct = float(a5_rates.loc[True, "mean"] * 100)
    a5_ontime_pct = float(a5_rates.loc[False, "mean"] * 100)

    # A6: store with highest November late share, then first calendar week
    # (Monday-starting, IST) for that store with weekly late share > 25%.
    november = delivered.loc[delivered["order_month"].eq("2026-11")]
    store_late = november.groupby("store_id")["late"].agg(late_orders="sum", delivered_orders="size", late_share="mean")
    a6_store = str(store_late["late_share"].idxmax())
    a6_late_share = float(store_late.loc[a6_store, "late_share"] * 100)
    store_history = delivered.loc[delivered["store_id"].eq(a6_store)]
    weekly_late = store_history.groupby("week_monday")["late"].agg(late_orders="sum", delivered_orders="size", late_share="mean").reset_index()
    weekly_late = weekly_late.sort_values("week_monday")
    first_bad_week = weekly_late.loc[weekly_late["late_share"].gt(0.25)].iloc[0]
    a6_week = str(first_bad_week["week_monday"])

    # A7: refund anomaly review. The four most anomalous riders are the clear
    # outliers in refunded amount; inspect their accounts, then sum ALL clean
    # refunds to those accounts (not just the four riders' own orders).
    refunded_delivered = delivered.loc[delivered["refunds_inr"].gt(0)].copy()
    rider_audit = refunded_delivered.groupby("rider_id").agg(
        rider_refund_inr=("refunds_inr", "sum"),
        refunded_orders=("order_id", "nunique"),
        customer_accounts=("customer_id", "nunique"),
    ).sort_values("rider_refund_inr", ascending=False)
    a7_riders = rider_audit.head(4).index.astype(str).tolist()
    a7_accounts = set(refunded_delivered.loc[refunded_delivered["rider_id"].isin(a7_riders), "customer_id"])
    a7_account_total = float(delivered.loc[delivered["customer_id"].isin(a7_accounts), "refunds_inr"].sum())
    a7_four_rider_total = float(refunded_delivered.loc[refunded_delivered["rider_id"].isin(a7_riders), "refunds_inr"].sum())

    # A8: app analytics is a separate source; use it for conversion only.
    sessions["date_ist_dt"] = pd.to_datetime(sessions["date_ist"])
    app_period = sessions.loc[
        sessions["date_ist_dt"].between("2026-09-01", "2026-11-30")
    ].copy()
    overall_app = app_period.groupby("app_version").agg(
        sessions=("sessions", "sum"), orders_placed=("orders_placed", "sum")
    )
    overall_app["conversion"] = overall_app["orders_placed"] / overall_app["sessions"]
    city_app = app_period.groupby(["city", "app_version"]).agg(
        sessions=("sessions", "sum"), orders_placed=("orders_placed", "sum")
    ).reset_index()
    city_app["conversion"] = city_app["orders_placed"] / city_app["sessions"]
    city_conversion = city_app.pivot(index="city", columns="app_version", values="conversion")
    city_5_sessions = city_app.loc[city_app["app_version"].eq(5.0)].set_index("city")["sessions"]
    weighted_city_diff = float(
        ((city_conversion[5.0] - city_conversion[4.9]) * city_5_sessions).sum() / city_5_sessions.sum()
    )
    a8_v49 = float(overall_app.loc[4.9, "conversion"] * 100)
    a8_v50 = float(overall_app.loc[5.0, "conversion"] * 100)
    a8_diff_pp = weighted_city_diff * 100
    a8_verdict = "better" if a8_diff_pp > 0 else "worse"

    # A9: identify customers with a clean delivered order before 1-Oct-2026 IST.
    cutoff_oct = pd.Timestamp("2026-10-01", tz=IST)
    existing_customer_ids = set(delivered.loc[delivered["order_ts_ist"] < cutoff_oct, "customer_id"])
    fest_orders = delivered.loc[delivered["coupon_code"].eq("FEST50")].copy()
    a9_existing_share = float(fest_orders["customer_id"].isin(existing_customer_ids).mean() * 100)
    existing_orders = delivered.loc[delivered["customer_id"].isin(existing_customer_ids)]
    a9_aug_sep_gmv = float(existing_orders.loc[existing_orders["order_month"].isin(["2026-08", "2026-09"]), "gmv"].mean())
    a9_oct_nov_gmv = float(existing_orders.loc[existing_orders["order_month"].isin(["2026-10", "2026-11"]), "gmv"].mean())

    # A10: October marketing spend / non-QA October signups by acquisition channel.
    customers["signup_month"] = customers["signup_ts_ist"].dt.strftime("%Y-%m")
    oct_signups = customers.loc[customers["signup_month"].eq("2026-10")].groupby("acquisition_channel")["customer_id"].nunique()
    marketing["date_ist_dt"] = pd.to_datetime(marketing["date_ist"])
    october_spend = marketing.loc[marketing["date_ist_dt"].between("2026-10-01", "2026-10-31")].groupby("channel")["spend_inr"].sum()
    channels = ["google_ads", "meta_ads", "referral", "influencer"]
    a10 = pd.DataFrame({"spend_inr": october_spend.reindex(channels), "signups": oct_signups.reindex(channels)})
    a10["cac_inr"] = a10["spend_inr"] / a10["signups"]
    a10_cheapest = str(a10["cac_inr"].idxmin())
    a10_most_expensive = str(a10["cac_inr"].idxmax())

    # Part B support: clean monthly delivered KPIs and per-order CM bridge.
    monthly = delivered.groupby("order_month").agg(
        delivered_orders=("order_id", "size"),
        gmv_inr=("gmv", "sum"),
        net_revenue_inr=("net_revenue", "sum"),
        avg_cm_inr=("cm", "mean"),
        total_cm_inr=("cm", "sum"),
        negative_cm_share=("cm", lambda s: float((s < 0).mean())),
        avg_discount_inr=("discount", "mean"),
    )
    monthly.to_csv(out_dir / "clean_monthly_kpis.csv")

    bridge_fields = ["gmv", "discount", "delivery_fee", "cogs", "rider_payout", "packaging", "gateway", "refunds_inr", "cm"]
    means = delivered.loc[delivered["order_month"].isin(["2026-09", "2026-11"])].groupby("order_month")[bridge_fields].mean()
    sep, nov = means.loc["2026-09"], means.loc["2026-11"]
    bridge = pd.DataFrame([
        ("Starting CM (Sep)", float(sep["cm"])),
        ("GMV change", float(nov["gmv"] - sep["gmv"])),
        ("Discount change", float(-(nov["discount"] - sep["discount"]))),
        ("Delivery-fee change", float(nov["delivery_fee"] - sep["delivery_fee"])),
        ("COGS change", float(-(nov["cogs"] - sep["cogs"]))),
        ("Rider-payout change", float(-(nov["rider_payout"] - sep["rider_payout"]))),
        ("Packaging change", float(-(nov["packaging"] - sep["packaging"]))),
        ("Payment-gateway change", float(-(nov["gateway"] - sep["gateway"]))),
        ("Refund change", float(-(nov["refunds_inr"] - sep["refunds_inr"]))),
        ("Ending CM (Nov)", float(nov["cm"])),
    ], columns=["bridge_line", "impact_inr_per_order"])
    bridge.to_csv(out_dir / "september_to_november_cm_bridge.csv", index=False)

    # Dashboard reconciliation: raw placed rows vs clean delivered orders.
    raw_dedup = raw_orders.drop_duplicates().copy()
    raw_dedup_month = raw_dedup.groupby("order_month").agg(rows_after_dedup=("order_id", "size"), gmv_after_dedup=("gmv", "sum"))
    no_qa = raw_dedup.loc[~raw_dedup["customer_id"].astype(str).str.startswith("QA")].copy()
    no_qa_month = no_qa.groupby("order_month").agg(rows_after_qa=("order_id", "size"), gmv_after_qa=("gmv", "sum"))
    clean_all_month = orders.groupby("order_month").agg(clean_placed_orders=("order_id", "size"), clean_placed_gmv=("gmv", "sum"))
    dashboard_recon = raw_dashboard.join(raw_dedup_month).join(no_qa_month).join(clean_all_month).join(
        monthly[["delivered_orders", "gmv_inr"]]
    )
    dashboard_recon.to_csv(out_dir / "dashboard_reconciliation.csv")

    # Extra Part B diagnostics: campaign, city refunds and A7 monthly run-rate.
    campaign = delivered.assign(
        campaign_group=np.where(delivered["coupon_code"].eq("FEST50"), "FEST50", "Other")
    ).groupby(["order_month", "campaign_group"]).agg(
        orders=("order_id", "size"),
        avg_gmv_inr=("gmv", "mean"),
        avg_discount_inr=("discount", "mean"),
        total_discount_inr=("discount", "sum"),
        avg_cm_inr=("cm", "mean"),
        negative_cm_share=("cm", lambda s: float((s < 0).mean())),
    )
    campaign.to_csv(out_dir / "fest50_campaign_diagnostics.csv")

    city_delivered = delivered.merge(
        stores[["store_id", "city"]].rename(columns={"city": "service_city"}),
        on="store_id", how="left"
    )
    city_refunds = city_delivered.groupby("service_city").agg(
        delivered_orders=("order_id", "size"),
        refunded_orders=("refunds_inr", lambda s: int((s > 0).sum())),
        total_refunds_inr=("refunds_inr", "sum"),
        refunds_per_delivered_order_inr=("refunds_inr", "mean"),
    )
    city_refunds["refund_incidence"] = city_refunds["refunded_orders"] / city_refunds["delivered_orders"]
    city_refunds.to_csv(out_dir / "city_refund_diagnostics.csv")

    group_refunds_monthly = delivered.loc[delivered["customer_id"].isin(a7_accounts)].groupby("order_month").agg(
        group_refunds_inr=("refunds_inr", "sum"),
        group_refund_orders=("refunds_inr", lambda s: int((s > 0).sum())),
        accounts_with_refunds=("customer_id", lambda s: int(s[delivered.loc[s.index, "refunds_inr"].gt(0)].nunique())),
    )
    group_refunds_monthly.to_csv(out_dir / "a7_flagged_accounts_monthly_refunds.csv")

    # A7 and A6 supporting tables.
    rider_audit.to_csv(out_dir / "a7_rider_refund_anomalies.csv")
    store_late.sort_values("late_share", ascending=False).to_csv(out_dir / "a6_november_store_late_shares.csv")
    weekly_late.to_csv(out_dir / "a6_winning_store_weekly_late_share.csv", index=False)
    city_conversion.to_csv(out_dir / "a8_city_conversion.csv")
    a10.to_csv(out_dir / "a10_october_cac.csv")

    # Additional diagnostic: suspicious riders' refunds are mainly item-missing.
    suspect_refund_rows = refunds.merge(
        refunded_delivered.loc[refunded_delivered["rider_id"].isin(a7_riders), ["order_id", "rider_id"]],
        on="order_id", how="inner"
    )
    a7_item_missing_share = float(suspect_refund_rows["reason"].eq("item_missing").mean() * 100)

    answer_sheet = {
        "A1_clean_delivered_orders": a1,
        "A2_october_net_revenue_inr_rounded": int(round(a2_exact)),
        "A2_october_net_revenue_inr_exact": a2_exact,
        "A3_september_avg_cm_inr": round(a3_sep, 2),
        "A3_november_avg_cm_inr": round(a3_nov, 2),
        "A4_july_cohort_customers": a4_size,
        "A4_repeat_within_30d_pct": round(a4_repeat_pct, 2),
        "A5_late_first_order_repeat_pct": round(a5_late_pct, 2),
        "A5_ontime_first_order_repeat_pct": round(a5_ontime_pct, 2),
        "A6_store_id": a6_store,
        "A6_first_week_above_25pct_monday": a6_week,
        "A6_november_late_share_pct": round(a6_late_share, 2),
        "A7_rider_ids": a7_riders,
        "A7_customer_accounts": len(a7_accounts),
        "A7_total_refunds_to_accounts_inr_rounded": int(round(a7_account_total)),
        "A7_total_refunds_to_accounts_inr_exact": a7_account_total,
        "A7_refunds_on_four_rider_orders_inr_exact": a7_four_rider_total,
        "A7_item_missing_share_of_four_rider_refund_rows_pct": round(a7_item_missing_share, 2),
        "A8_v49_conversion_pct": round(a8_v49, 3),
        "A8_v50_conversion_pct": round(a8_v50, 3),
        "A8_weighted_within_city_difference_pp": round(a8_diff_pp, 3),
        "A8_within_city_verdict": a8_verdict,
        "A9_fest50_existing_customer_order_share_pct": round(a9_existing_share, 2),
        "A9_existing_customers_avg_gmv_aug_sep_inr": round(a9_aug_sep_gmv, 2),
        "A9_existing_customers_avg_gmv_oct_nov_inr": round(a9_oct_nov_gmv, 2),
        "A10_october_cac_inr": {k: round(float(v), 2) for k, v in a10["cac_inr"].items()},
        "A10_cheapest_channel": a10_cheapest,
        "A10_most_expensive_channel": a10_most_expensive,
    }
    with open(out_dir / "answer_sheet.json", "w", encoding="utf-8") as f:
        json.dump(answer_sheet, f, indent=2)

    # Print the answer sheet and selected diagnostics.
    print("\n=== PART A ANSWER SHEET ===")
    for key, value in answer_sheet.items():
        print(f"{key}: {value}")

    print("\n=== CLEAN MONTHLY DELIVERED ORDERS / GMV / CM ===")
    print(monthly.round(2).to_string())

    print("\n=== SEPTEMBER TO NOVEMBER CM BRIDGE (₹ PER ORDER) ===")
    print(bridge.round(2).to_string(index=False))

    print("\n=== DATA CLEANING AUDIT ===")
    print({
        "raw_order_rows": int(len(raw_orders)),
        "exact_duplicate_rows_removed": int(raw_orders.duplicated().sum()),
        "rows_after_dedup": int(rows_after_dedup),
        "qa_rows_removed_after_dedup": qa_rows_removed,
        "s000_rows_removed_after_qa": s000_rows_removed,
        "clean_order_rows_all_statuses": int(len(orders)),
        "clean_delivered_orders": a1,
        "clean_cancelled_orders": int(orders["status"].eq("cancelled").sum()),
        "pune_post_cutover_rows_scaled_from_paise": int(pos_mask_raw.sum()),
    })

    print(f"\nOutputs saved to: {out_dir.resolve()}")


if __name__ == "__main__":
    main()
