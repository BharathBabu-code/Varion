import React from 'react';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Filler,
  Tooltip,
  Legend,
} from 'chart.js';
import { Line } from 'react-chartjs-2';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Filler,
  Tooltip,
  Legend
);

function getModeStroke(name, isDark) {
  const n = (name || '').toLowerCase();
  if (n.includes('metro')) return isDark ? '#a78bfa' : '#7c3aed';
  if (n.includes('bus')) return isDark ? '#38bdf8' : '#0284c7';
  if (n.includes('auto')) return isDark ? '#facc15' : '#ca8a04';
  return isDark ? '#cbd5e1' : '#334155';
}

function buildRiskGradient(ctx, chartArea, isDark, isPrimary) {
  if (!chartArea) {
    return isDark ? 'rgba(52, 211, 153, 0.16)' : 'rgba(15, 118, 110, 0.12)';
  }
  const grad = ctx.createLinearGradient(chartArea.left, 0, chartArea.right, 0);
  if (isPrimary) {
    // Multi-zone horizontal gradient: Sage (P50) -> Amber (buffer) -> Crimson (tail-risk)
    grad.addColorStop(0, isDark ? 'rgba(52, 211, 153, 0.34)' : 'rgba(15, 118, 110, 0.28)');
    grad.addColorStop(0.45, isDark ? 'rgba(251, 191, 36, 0.26)' : 'rgba(180, 83, 9, 0.2)');
    grad.addColorStop(1, isDark ? 'rgba(251, 113, 133, 0.3)' : 'rgba(190, 18, 60, 0.24)');
  } else {
    grad.addColorStop(0, isDark ? 'rgba(148, 163, 184, 0.08)' : 'rgba(71, 85, 105, 0.07)');
    grad.addColorStop(1, isDark ? 'rgba(251, 113, 133, 0.12)' : 'rgba(190, 18, 60, 0.1)');
  }
  return grad;
}

export default function DistributionChart({ xAxisMinutes, routes, theme = 'dark' }) {
  if (!xAxisMinutes?.length || !routes?.length) return null;

  const isDark = theme === 'dark';
  const tickColor = isDark ? '#94a3b8' : '#475569';
  const gridColor = isDark ? 'rgba(255, 255, 255, 0.06)' : 'rgba(15, 23, 42, 0.06)';

  const datasets = routes.map((route) => {
    const stroke = getModeStroke(route.name, isDark);
    const isPrimary = Boolean(route.is_recommended);
    return {
      label: `${route.name} (Usually ${Math.round(route.p50_min)}m, up to ${Math.round(route.p95_min)}m)`,
      data: route.distribution_bins,
      borderColor: stroke,
      backgroundColor: (context) => {
        const { ctx, chartArea } = context.chart;
        return buildRiskGradient(ctx, chartArea, isDark, isPrimary);
      },
      borderWidth: isPrimary ? 2.8 : 2,
      fill: true,
      tension: 0.4,
      pointRadius: 0,
      pointHoverRadius: 4,
    };
  });

  const data = {
    labels: xAxisMinutes.map((m) => `${Math.round(m)}m`),
    datasets,
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    interaction: {
      mode: 'index',
      intersect: false,
    },
    plugins: {
      legend: {
        position: 'top',
        labels: {
          color: tickColor,
          usePointStyle: true,
          boxWidth: 8,
          font: { family: 'Instrument Sans, sans-serif', size: 12 },
        },
      },
      tooltip: {
        backgroundColor: isDark ? '#111827' : '#ffffff',
        titleColor: isDark ? '#f1f5f9' : '#0f172a',
        bodyColor: isDark ? '#cbd5e1' : '#334155',
        borderColor: isDark ? 'rgba(255, 255, 255, 0.14)' : 'rgba(15, 23, 42, 0.12)',
        borderWidth: 1,
        titleFont: { family: 'Sora, sans-serif', weight: 600, size: 12 },
        bodyFont: { family: 'JetBrains Mono, monospace', size: 11 },
        padding: 10,
        callbacks: {
          label: (ctx) => `${ctx.dataset.label.split(' (')[0]}: ${ctx.parsed.y.toFixed(1)}% chance`,
        },
      },
    },
    scales: {
      x: {
        grid: { display: false },
        border: { display: false },
        ticks: {
          color: tickColor,
          maxTicksLimit: 10,
          font: { family: 'JetBrains Mono, monospace', size: 10 },
        },
        title: {
          display: true,
          text: 'Trip Duration (Minutes)',
          color: tickColor,
          font: { family: 'Instrument Sans, sans-serif', size: 11 },
        },
      },
      y: {
        grid: { color: gridColor },
        border: { display: false },
        ticks: {
          color: tickColor,
          font: { family: 'JetBrains Mono, monospace', size: 10 },
          callback: (val) => `${val}%`,
        },
        title: {
          display: true,
          text: 'Likelihood',
          color: tickColor,
          font: { family: 'Instrument Sans, sans-serif', size: 11 },
        },
      },
    },
  };

  return (
    <div style={{ height: '275px', width: '100%' }}>
      <Line data={data} options={options} />
    </div>
  );
}
