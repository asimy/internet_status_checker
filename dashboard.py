import marimo

__generated_with = "0.7.0"
app = marimo.App(width="medium")


@app.cell
def _():
    import sqlite3
    from pathlib import Path

    import marimo as mo
    import pandas as pd
    import plotly.express as px
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    return Path, go, make_subplots, mo, pd, px, sqlite3


@app.cell
def _(Path, mo):
    default_db = Path.home() / ".local" / "share" / "internet_status_checker" / "history.db"
    db_path_input = mo.ui.text(
        value=str(default_db),
        label="Database path",
        full_width=True,
    )
    mo.md(f"# Internet Status Dashboard\n\n{db_path_input}")
    return db_path_input, default_db


@app.cell
def _(Path, db_path_input, mo, pd, sqlite3):
    db_file = Path(db_path_input.value)
    if not db_file.exists():
        mo.stop(True, mo.md(f"**Database not found:** `{db_file}`"))

    conn = sqlite3.connect(str(db_file))

    checks_df = pd.read_sql_query("SELECT * FROM checks ORDER BY timestamp ASC", conn)
    checks_df["timestamp"] = pd.to_datetime(checks_df["timestamp"])

    site_checks_df = pd.read_sql_query("SELECT * FROM site_checks ORDER BY timestamp ASC", conn)
    site_checks_df["timestamp"] = pd.to_datetime(site_checks_df["timestamp"])

    baselines_df = pd.read_sql_query("SELECT * FROM site_baselines", conn)
    conn.close()

    mo.md(
        f"Loaded **{len(checks_df)}** checks and "
        f"**{len(site_checks_df)}** site checks "
        f"from `{db_file.name}`"
    )
    return baselines_df, checks_df, conn, db_file, site_checks_df


@app.cell
def _(checks_df, mo, px):
    mo.md("## Overall Connectivity")

    if len(checks_df) == 0:
        mo.stop(True, mo.md("No check data recorded yet."))

    return ()


@app.cell
def _(checks_df, make_subplots, go):
    fig_overview = make_subplots(
        rows=3,
        cols=1,
        shared_xaxes=True,
        subplot_titles=("Latency (ms)", "Download Speed (Mbps)", "Packet Loss (%)"),
        vertical_spacing=0.08,
    )
    fig_overview.add_trace(
        go.Scatter(
            x=checks_df["timestamp"],
            y=checks_df["latency_ms"],
            mode="lines+markers",
            name="Latency",
            marker=dict(size=3),
            line=dict(width=1),
        ),
        row=1,
        col=1,
    )
    fig_overview.add_trace(
        go.Scatter(
            x=checks_df["timestamp"],
            y=checks_df["speed_mbps"],
            mode="lines+markers",
            name="Speed",
            marker=dict(size=3),
            line=dict(width=1),
        ),
        row=2,
        col=1,
    )
    fig_overview.add_trace(
        go.Scatter(
            x=checks_df["timestamp"],
            y=checks_df["packet_loss_pct"],
            mode="lines+markers",
            name="Packet Loss",
            marker=dict(size=3),
            line=dict(width=1, color="red"),
        ),
        row=3,
        col=1,
    )
    fig_overview.update_layout(height=700, showlegend=False)
    fig_overview
    return (fig_overview,)


@app.cell
def _(checks_df, go, pd):
    # DNS resolution over time
    dns_fig = go.Figure()
    dns_fig.add_trace(
        go.Scatter(
            x=checks_df["timestamp"],
            y=checks_df["dns_resolution_ms"],
            mode="lines+markers",
            name="DNS Resolution",
            marker=dict(size=3),
            line=dict(width=1),
        )
    )
    dns_fig.update_layout(
        title="DNS Resolution Time (ms)",
        height=300,
        xaxis_title="Time",
        yaxis_title="ms",
    )
    dns_fig
    return (dns_fig,)


@app.cell
def _(mo, site_checks_df):
    mo.md("## Site Response Times")
    sites = site_checks_df["url"].unique().tolist() if len(site_checks_df) > 0 else []
    if not sites:
        mo.stop(True, mo.md("No site check data recorded yet."))
    return (sites,)


@app.cell
def _(baselines_df, go, make_subplots, site_checks_df, sites):
    fig_sites = make_subplots(
        rows=len(sites),
        cols=1,
        shared_xaxes=True,
        subplot_titles=[s for s in sites],
        vertical_spacing=0.05 if len(sites) > 1 else 0.1,
    )
    for i, site_url in enumerate(sites, 1):
        site_data = site_checks_df[
            (site_checks_df["url"] == site_url) & (site_checks_df["response_time_ms"].notna())
        ]
        fig_sites.add_trace(
            go.Scatter(
                x=site_data["timestamp"],
                y=site_data["response_time_ms"],
                mode="lines+markers",
                name=site_url,
                marker=dict(size=3),
                line=dict(width=1),
            ),
            row=i,
            col=1,
        )
        # Add baseline threshold line if available
        bl = baselines_df[baselines_df["url"] == site_url]
        if len(bl) > 0:
            mean_val = bl.iloc[0]["mean_ms"]
            std_val = bl.iloc[0]["stddev_ms"]
            threshold = mean_val + 2 * std_val
            fig_sites.add_hline(
                y=threshold,
                line_dash="dash",
                line_color="red",
                annotation_text=f"threshold ({threshold:.0f}ms)",
                row=i,
                col=1,
            )
            fig_sites.add_hline(
                y=mean_val,
                line_dash="dot",
                line_color="green",
                annotation_text=f"mean ({mean_val:.0f}ms)",
                row=i,
                col=1,
            )

    fig_sites.update_layout(height=300 * max(len(sites), 1), showlegend=False)
    fig_sites
    return (fig_sites,)


@app.cell
def _(mo):
    mo.md("## Temporal Patterns")
    return ()


@app.cell
def _(checks_df, pd, px):
    # Hour-of-day x day-of-week heatmap for status
    temporal = checks_df.copy()
    temporal["hour"] = temporal["timestamp"].dt.hour
    temporal["weekday"] = temporal["timestamp"].dt.day_name()
    temporal["is_degraded"] = temporal["status"].isin(["degraded", "down"]).astype(int)

    day_order = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    ]
    heatmap_data = (
        temporal.groupby(["weekday", "hour"])["is_degraded"]
        .mean()
        .reset_index()
        .pivot(index="weekday", columns="hour", values="is_degraded")
        .reindex(day_order)
        .fillna(0)
    )

    fig_heatmap = px.imshow(
        heatmap_data,
        labels=dict(x="Hour of Day", y="Day of Week", color="Degraded Rate"),
        color_continuous_scale="RdYlGn_r",
        aspect="auto",
        title="Degradation Rate by Hour and Day of Week",
    )
    fig_heatmap.update_layout(height=350)
    fig_heatmap
    return fig_heatmap, heatmap_data, temporal


@app.cell
def _(mo, site_checks_df, sites, pd, px):
    # Per-site hourly response time heatmap
    if len(site_checks_df) == 0:
        mo.stop(True)

    site_temporal = site_checks_df.copy()
    site_temporal["hour"] = site_temporal["timestamp"].dt.hour
    site_temporal["weekday"] = site_temporal["timestamp"].dt.day_name()

    day_order_2 = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    ]

    site_heatmaps = []
    for site_url in sites:
        site_data = site_temporal[
            (site_temporal["url"] == site_url) & (site_temporal["response_time_ms"].notna())
        ]
        if len(site_data) == 0:
            continue
        pivot = (
            site_data.groupby(["weekday", "hour"])["response_time_ms"]
            .mean()
            .reset_index()
            .pivot(index="weekday", columns="hour", values="response_time_ms")
            .reindex(day_order_2)
            .fillna(0)
        )
        fig = px.imshow(
            pivot,
            labels=dict(x="Hour of Day", y="Day of Week", color="Avg Response (ms)"),
            color_continuous_scale="YlOrRd",
            aspect="auto",
            title=f"Avg Response Time: {site_url}",
        )
        fig.update_layout(height=300)
        site_heatmaps.append(fig)

    for fig in site_heatmaps:
        fig  # noqa: B018 - marimo displays the last expression
    return day_order_2, site_heatmaps, site_temporal


@app.cell
def _(baselines_df, mo):
    mo.md("## Current Baselines")
    if len(baselines_df) > 0:
        mo.ui.table(baselines_df)
    else:
        mo.md("No baselines computed yet.")
    return ()


if __name__ == "__main__":
    app.run()
