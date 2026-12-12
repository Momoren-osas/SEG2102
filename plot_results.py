import os
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(BASE_DIR, 'results')

sns.set_theme(style="whitegrid")
df = pd.read_csv(os.path.join(RESULTS_DIR, 'raw_benchmark_results.csv'))

max_scale = df['Scale'].max()
subset = df[df['Scale'] == max_scale]

# Fig 1: p95 Tail Latency Scaling Across Concurrency Levels
plt.figure(figsize=(9, 5))
for method, grp in subset.groupby('Method'):
    plt.errorbar(
        grp['Threads'], grp['p95_Latency_ms'], yerr=grp['Std_Latency_ms'],
        marker='o', capsize=4, linewidth=2, label=method
    )
plt.title(f'p95 Tail Latency vs. Concurrency Level (N = {max_scale} Records)', fontsize=12)
plt.xlabel('Concurrent Worker Threads', fontsize=10)
plt.ylabel('p95 Tail Latency (ms)', fontsize=10)
plt.legend()
plt.tight_layout()
plt.savefig(os.path.join(RESULTS_DIR, 'p95_latency_comparison.png'), dpi=300)
plt.close()

# Fig 2: Throughput Comparison Bar Chart at Max Concurrency
max_threads = subset['Threads'].max()
bar_sub = subset[subset['Threads'] == max_threads]

plt.figure(figsize=(8, 5))
plt.bar(
    bar_sub['Method'], bar_sub['Throughput_ops'],
    yerr=bar_sub['Std_Throughput_ops'], capsize=5,
    color=['#4c72b0', '#dd8452', '#55a868', '#c44e52']
)
plt.title(f'Throughput Comparison at {max_threads} Threads (N = {max_scale} Records)', fontsize=12)
plt.ylabel('Throughput (Operations / sec)', fontsize=10)
plt.xticks(rotation=15)
plt.tight_layout()
plt.savefig(os.path.join(RESULTS_DIR, 'throughput_ablation.png'), dpi=300)
plt.close()

print("Saved results/p95_latency_comparison.png and results/throughput_ablation.png")