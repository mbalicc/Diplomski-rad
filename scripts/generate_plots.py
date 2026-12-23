#!/usr/bin/env python3
import os
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# Podešavanje stila grafikona
sns.set_theme(style="whitegrid", palette="muted")
plt.rcParams.update({
    'font.size': 12,
    'axes.labelsize': 13,
    'axes.titlesize': 14,
    'xtick.labelsize': 11,
    'ytick.labelsize': 11,
    'legend.fontsize': 11,
    'figure.autolayout': True
})

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
RESULTS_DIR = os.path.join(BASE_DIR, 'results')
PLOTS_DIR = os.path.join(BASE_DIR, 'plots')
os.makedirs(PLOTS_DIR, exist_ok=True)

def find_file(scenario, is_churn=False):
    prefix = "churn_" if is_churn else ""
    patterns = [
        f"{prefix}{scenario}_benchmark2.csv",
        f"{prefix}{scenario}_benchmark.csv"
    ]
    for pattern in patterns:
        path = os.path.join(RESULTS_DIR, pattern)
        if os.path.exists(path):
            return path
    return None

def load_data(is_churn=False):
    scenarios = ["direct", "session", "transaction"]
    dfs = []
    for sc in scenarios:
        filepath = find_file(sc, is_churn=is_churn)
        if filepath:
            print(f"Učitavam [{ 'CHURN' if is_churn else 'PERSISTENT' }] {sc}: {os.path.basename(filepath)}")
            df = pd.read_csv(filepath)
            df['scenario'] = sc.capitalize()
            dfs.append(df)
        else:
            print(f"UPOZORENJE: Nije pronađen fajl za scenario: {sc} (churn={is_churn})")

    if dfs:
        return pd.concat(dfs, ignore_index=True)
    return None

# --- 1. GRAFIKON: Persistent TPS ---
print("\n--- 1. Grafikon: Perzistentne veze - TPS ---")
df_persistent = load_data(is_churn=False)
if df_persistent is not None:
    plt.figure(figsize=(9, 5))
    sns.lineplot(
        data=df_persistent, x='clients', y='tps',
        hue='scenario', style='scenario',
        markers=True, dashes=False, linewidth=2.5, markersize=8
    )
    plt.title('Performanse protoka transakcija (Perzistentne veze)')
    plt.xlabel('Broj konkurentnih klijenata')
    plt.ylabel('Transakcija po sekundi (TPS)')
    plt.ylim(0, 3500)
    plt.grid(True, linestyle='--', alpha=0.6)
    plt.legend(title='Režim rada')
    plt.savefig(os.path.join(PLOTS_DIR, 'tps_persistent_comparison.png'), dpi=300, bbox_inches='tight')
    plt.close()

# --- 2. GRAFIKON: Persistent Latency ---
print("\n--- 2. Grafikon: Perzistentne veze - Latencija ---")
if df_persistent is not None and 'latency_avg_ms' in df_persistent.columns:
    df_lat = df_persistent[df_persistent['latency_avg_ms'] != 'ERR'].copy()
    df_lat['latency_avg_ms'] = pd.to_numeric(df_lat['latency_avg_ms'])

    plt.figure(figsize=(9, 5))
    sns.lineplot(
        data=df_lat, x='clients', y='latency_avg_ms',
        hue='scenario', style='scenario',
        markers=True, dashes=False, linewidth=2.5, markersize=8
    )
    plt.title('Prosječna latencija po transakciji (Perzistentne veze)')
    plt.xlabel('Broj konkurentnih klijenata')
    plt.ylabel('Prosječna latencija (ms)')
    plt.ylim(bottom=0)
    plt.grid(True, linestyle='--', alpha=0.6)
    plt.legend(title='Režim rada')
    plt.savefig(os.path.join(PLOTS_DIR, 'latency_persistent_comparison.png'), dpi=300, bbox_inches='tight')
    plt.close()

# --- 3. GRAFIKON: Churn TPS ---
print("\n--- 3. Grafikon: Connection Churn (-C) - TPS ---")
df_churn = load_data(is_churn=True)
if df_churn is not None:
    plt.figure(figsize=(9, 5))
    sns.lineplot(
        data=df_churn, x='clients', y='tps',
        hue='scenario', style='scenario',
        markers=True, dashes=False, linewidth=2.5, markersize=8
    )
    plt.title('Uticaj kratkotrajnih konekcija na protok (Connection Churn -C)')
    plt.xlabel('Broj konkurentnih klijenata')
    plt.ylabel('Transakcija po sekundi (TPS)')
    plt.ylim(0, 2250)
    plt.grid(True, linestyle='--', alpha=0.6)
    plt.legend(title='Režim rada')
    plt.savefig(os.path.join(PLOTS_DIR, 'churn_tps_comparison.png'), dpi=300, bbox_inches='tight')
    plt.close()

# --- 4. GRAFIKON: Churn Latency ---
print("\n--- 4. Grafikon: Connection Churn (-C) - Latencija ---")
if df_churn is not None and 'latency_avg_ms' in df_churn.columns:
    df_churn_lat = df_churn[df_churn['latency_avg_ms'] != 'ERR'].copy()
    df_churn_lat['latency_avg_ms'] = pd.to_numeric(df_churn_lat['latency_avg_ms'])

    plt.figure(figsize=(9, 5))
    sns.lineplot(
        data=df_churn_lat, x='clients', y='latency_avg_ms',
        hue='scenario', style='scenario',
        markers=True, dashes=False, linewidth=2.5, markersize=8
    )
    plt.title('Prosječna latencija po transakciji (Connection Churn -C)')
    plt.xlabel('Broj konkurentnih klijenata')
    plt.ylabel('Prosječna latencija (ms)')
    plt.ylim(bottom=0)
    plt.grid(True, linestyle='--', alpha=0.6)
    plt.legend(title='Režim rada')
    plt.savefig(os.path.join(PLOTS_DIR, 'churn_latency_comparison.png'), dpi=300, bbox_inches='tight')
    plt.close()

print("\nUspješno generisana sva 4 vizuelno ujednačena linijska grafikona u folderu 'plots/'!")
