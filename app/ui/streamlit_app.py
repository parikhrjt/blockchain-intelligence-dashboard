"""Streamlit dashboard for blockchain intelligence."""

import os

import pandas as pd
import requests
import streamlit as st

API_BASE = os.getenv("API_BASE_URL", "http://localhost:8000")


def _fetch(endpoint: str) -> dict | list | None:
    try:
        response = requests.get(f"{API_BASE}{endpoint}", timeout=15)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        st.error(f"API error ({endpoint}): {exc}")
        return None


def render_header():
    st.set_page_config(
        page_title="Blockchain Intelligence",
        page_icon="⛓️",
        layout="wide",
    )
    st.title("⛓️ Blockchain Intelligence Dashboard")
    st.caption("Public-data analytics — CoinGecko prices, DefiLlama TVL, whale alerts")


def render_health():
    data = _fetch("/health")
    if not data:
        return
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Status", data.get("status", "unknown").upper())
    col2.metric("Version", data.get("version", "—"))
    col3.metric("Database", data.get("database", "—"))
    col4.metric("Scheduler", "ON" if data.get("scheduler_enabled") else "OFF")


def render_prices():
    st.subheader("📈 Token Prices & Movers")
    data = _fetch("/prices")
    if not data:
        return

    prices = data.get("prices", [])
    if prices:
        df = pd.DataFrame(prices)
        if "price_change_24h_pct" in df.columns:
            df["price_change_24h_pct"] = df["price_change_24h_pct"].round(2)
        st.dataframe(df, use_container_width=True, hide_index=True)

        if len(prices) >= 1:
            chart_df = df[["symbol", "price_usd"]].set_index("symbol")
            st.bar_chart(chart_df)

    movers = data.get("movers", [])
    if movers:
        st.markdown("**Significant Movers (24h)**")
        for m in movers:
            emoji = "🟢" if m["price_change_24h_pct"] > 0 else "🔴"
            st.write(
                f"{emoji} **{m['symbol']}**: ${m['price_usd']:,.2f} "
                f"({m['price_change_24h_pct']:+.1f}%)"
            )


def render_tvl():
    st.subheader("🏦 DeFi TVL")
    data = _fetch("/tvl")
    if not data:
        return

    snapshots = data.get("snapshots", [])
    if snapshots:
        df = pd.DataFrame(snapshots)
        st.dataframe(df, use_container_width=True, hide_index=True)
        chart_df = df[["protocol", "tvl_usd"]].set_index("protocol")
        st.bar_chart(chart_df)

    spikes = data.get("spikes", [])
    if spikes:
        st.markdown("**TVL Spikes**")
        for s in spikes:
            st.warning(f"{s['protocol']}: {s['change_1d_pct']:+.1f}% (${s['tvl_usd']:,.0f})")


def render_whales():
    st.subheader("🐋 Whale Alerts & Top Wallets")
    data = _fetch("/wallets?limit=10")
    if not data:
        return

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Top Wallets by Activity Score**")
        wallets = data.get("wallets", [])
        if wallets:
            wdf = pd.DataFrame(wallets)
            st.dataframe(wdf, use_container_width=True, hide_index=True)
        else:
            st.info("No wallet data yet. Trigger a sync from the API.")

    with col2:
        st.markdown("**Recent Whale Transactions**")
        whales = data.get("whale_transactions", [])
        if whales:
            for tx in whales[:10]:
                direction = "📥" if tx["direction"] == "in" else "📤"
                st.write(
                    f"{direction} **${tx['amount_usd']:,.0f}** {tx['token_symbol']} "
                    f"— `{tx['wallet_address'][:12]}...`"
                )
        else:
            st.info("No whale transactions detected yet.")


def render_alerts():
    st.subheader("🚨 Alerts & Risk Signals")
    data = _fetch("/alerts?limit=20")
    if not data:
        return

    signals = data.get("risk_signals", [])
    if signals:
        st.markdown("**Active Risk Signals**")
        for sig in signals:
            severity_color = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(sig["severity"], "⚪")
            st.write(f"{severity_color} **{sig['type']}** — {sig['message']}")

    alerts = data.get("alerts", [])
    if alerts:
        st.markdown("**Recent Alerts**")
        adf = pd.DataFrame(alerts)
        st.dataframe(adf, use_container_width=True, hide_index=True)


def render_sync_button():
    st.sidebar.header("Actions")
    if st.sidebar.button("🔄 Trigger Data Sync"):
        try:
            response = requests.post(f"{API_BASE}/sync", json={"mock_tx_count": 30}, timeout=60)
            response.raise_for_status()
            result = response.json()
            st.sidebar.success(
                f"Synced: {result['prices']} prices, {result['tvl']} TVL, "
                f"{result['transactions']} txs"
            )
        except requests.RequestException as exc:
            st.sidebar.error(f"Sync failed: {exc}")

    st.sidebar.markdown("---")
    st.sidebar.markdown(f"**API:** `{API_BASE}`")


def main():
    render_header()
    render_health()
    st.divider()

    tab_prices, tab_tvl, tab_whales, tab_alerts = st.tabs(
        ["Prices", "TVL", "Whales", "Alerts"]
    )
    with tab_prices:
        render_prices()
    with tab_tvl:
        render_tvl()
    with tab_whales:
        render_whales()
    with tab_alerts:
        render_alerts()

    render_sync_button()


if __name__ == "__main__":
    main()
