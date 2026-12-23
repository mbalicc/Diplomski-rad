#!/usr/bin/env python3
import os
import pandas as pd
import numpy as np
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

def parse_mem_to_mb(mem_str):
    """Pretvara Docker MemUsage string (npr. '457.1MiB / 2GiB' ili '1.2GiB / 2GiB') u megabajte (MiB)."""
    try:
        val_part = str(mem_str).split('/')[0].strip()
        if 'GiB' in val_part:
            return float(val_part.replace('GiB', '').strip()) * 1024
        elif 'MiB' in val_part:
            return float(val_part.replace('MiB', '').strip())
        elif 'KiB' in val_part:
            return float(val_part.replace('KiB', '').strip()) / 1024
        elif 'B' in val_part:
            return float(val_part.replace('B', '').strip()) / (1024 * 1024)
        return np.nan
    except (ValueError, AttributeError):
        return np.nan

def find_stats_file(scenario, is_churn=False):
    prefix = "churn_" if is_churn else ""
    patterns = [
        f"{prefix}{scenario}_stats2.csv",
        f"{prefix}{scenario}_stats.csv"
    ]
    for pattern in patterns:
        path = os.path.join(RESULTS_DIR, pattern)
        if os.path.exists(path):
            return path
    return None

def load_and_clean_stats(is_churn=False):
    scenarios = ["direct", "session", "transaction"]
    dfs = []

    for sc in scenarios:
        filepath = find_stats_file(sc, is_churn=is_churn)
        if filepath:
            print(f"Učitavam STATS [{ 'CHURN' if is_churn else 'PERSISTENT' }] {sc}: {os.path.basename(filepath)}")
            df = pd.read_csv(filepath)
            df['scenario'] = sc.capitalize()

            # Čišćenje CPU kolone (%)
            df['cpu_float'] = df['cpu_perc'].astype(str).str.replace('%', '').str.strip()
            df['cpu_float'] = pd.to_numeric(df['cpu_float'], errors='coerce')

            # Čišćenje RAM kolone (MiB)
            df['mem_mb'] = df['mem_usage'].apply(parse_mem_to_mb)

            # Filtriramo redove koji su slučajno snimljeni tokom zastoja/pada (CPU ~ 0 ili NaN)
            df_valid = df[df['cpu_float'] > 0.5].copy()
            dfs.append(df_valid)
        else:
            print(f"UPOZORENJE: Nije pronađen stats fajl za: {sc} (churn={is_churn})")

    if dfs:
        full_df = pd.concat(dfs, ignore_index=True)
        # Računamo prosjek CPU-a i RAM-a po scenariju i broju klijenata
        avg_df = full_df.groupby(['scenario', 'clients'], as_index=False)[['cpu_float', 'mem_mb']].mean()
        return avg_df
    return None

# --- 1. GRAFIKON: Prosječni CPU - Perzistentne veze ---
print("\n--- 1. Grafikon: Prosječan CPU (Perzistentne veze) ---")
df_res_p = load_and_clean_stats(is_churn=False)
if df_res_p is not None:
    plt.figure(figsize=(9, 5))
    sns.lineplot(
        data=df_res_p, x='clients', y='cpu_float',
        hue='scenario', style='scenario',
        markers=True, dashes=False, linewidth=2.5, markersize=8
    )
    plt.axhline(200, color='#c44e52', linestyle='--', linewidth=1.4, alpha=0.8, label='Limit (200% / 2 vCPU)')
    plt.title('Prosječna iskorištenost CPU-a po opterećenju (Perzistentne veze)')
    plt.xlabel('Broj konkurentnih klijenata')
    plt.ylabel('Prosječan CPU (%) [200% = 2 vCPU]')
    plt.ylim(0, 225)
    plt.grid(True, linestyle='--', alpha=0.6)
    plt.legend(title='Režim rada', loc='lower left')
    plt.savefig(os.path.join(PLOTS_DIR, 'cpu_persistent_comparison.png'), dpi=300, bbox_inches='tight')
    plt.close()

# --- 2. GRAFIKON: Prosječni RAM - Perzistentne veze ---
print("\n--- 2. Grafikon: Prosječan RAM (Perzistentne veze) ---")
if df_res_p is not None:
    plt.figure(figsize=(9, 5))
    sns.lineplot(
        data=df_res_p, x='clients', y='mem_mb',
        hue='scenario', style='scenario',
        markers=True, dashes=False, linewidth=2.5, markersize=8
    )
    plt.axhline(2048, color='#c44e52', linestyle='--', linewidth=1.4, alpha=0.8, label='Limit (2048 MiB)')
    plt.title('Prosječna potrošnja radne memorije (Perzistentne veze)')
    plt.xlabel('Broj konkurentnih klijenata')
    plt.ylabel('Prosječan RAM (MiB)')
    plt.ylim(0, 2250)
    plt.grid(True, linestyle='--', alpha=0.6)
    plt.legend(title='Režim rada', loc='lower right', ncol=2)
    plt.savefig(os.path.join(PLOTS_DIR, 'ram_persistent_comparison.png'), dpi=300, bbox_inches='tight')
    plt.close()

# --- 3. GRAFIKON: Prosječni CPU - Connection Churn (-C) ---
print("\n--- 3. Grafikon: Prosječan CPU (Connection Churn -C) ---")
df_res_c = load_and_clean_stats(is_churn=True)
if df_res_c is not None:
    plt.figure(figsize=(9, 5))
    sns.lineplot(
        data=df_res_c, x='clients', y='cpu_float',
        hue='scenario', style='scenario',
        markers=True, dashes=False, linewidth=2.5, markersize=8
    )
    plt.axhline(200, color='#c44e52', linestyle='--', linewidth=1.4, alpha=0.8, label='Limit (200% / 2 vCPU)')
    plt.title('Prosječna iskorištenost CPU-a (Connection Churn -C)')
    plt.xlabel('Broj konkurentnih klijenata')
    plt.ylabel('Prosječan CPU (%) [200% = 2 vCPU]')
    plt.ylim(0, 225)
    plt.grid(True, linestyle='--', alpha=0.6)
    plt.legend(title='Režim rada', loc='lower left')
    plt.savefig(os.path.join(PLOTS_DIR, 'cpu_churn_comparison.png'), dpi=300, bbox_inches='tight')
    plt.close()

# --- 4. GRAFIKON: Prosječni RAM - Connection Churn (-C) ---
print("\n--- 4. Grafikon: Prosječan RAM (Connection Churn -C) ---")
if df_res_c is not None:
    plt.figure(figsize=(9, 5))
    sns.lineplot(
        data=df_res_c, x='clients', y='mem_mb',
        hue='scenario', style='scenario',
        markers=True, dashes=False, linewidth=2.5, markersize=8
    )
    plt.axhline(2048, color='#c44e52', linestyle='--', linewidth=1.4, alpha=0.8, label='Limit (2048 MiB)')
    plt.title('Prosječna potrošnja radne memorije (Connection Churn -C)')
    plt.xlabel('Broj konkurentnih klijenata')
    plt.ylabel('Prosječan RAM (MiB)')
    plt.ylim(0, 2250)
    plt.grid(True, linestyle='--', alpha=0.6)
    plt.legend(title='Režim rada', loc='lower right', ncol=2)
    plt.savefig(os.path.join(PLOTS_DIR, 'ram_churn_comparison.png'), dpi=300, bbox_inches='tight')
    plt.close()

print("\nUspješno generisana sva 4 grafikona iskorištenosti resursa u folderu 'plots/'!")
