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

const ROUTE_COLORS = [
  { border: '#c59b49', fill: 'rgba(197, 155, 73, 0.2)' },
  { border: '#b84458', fill: 'rgba(184, 68, 88, 0.17)' },
  { border: '#4a5d8a', fill: 'rgba(74, 93, 138, 0.17)' },
];

export default function DistributionChart({ xAxisMinutes, routes, theme = 'dark' }) {
  if (!xAxisMinutes?.length || !routes?.length) return null;

  const isDark = theme === 'dark';
  const tickColor = isDark ? '#b4bfd4' : '#624651';
  const gridColor = isDark ? 'rgba(148, 163, 184, 0.08)' : 'rgba(124, 36, 64, 0.08)';

  const datasets = routes.map((route, idx) => {
    const palette = route.is_recommended
      ? ROUTE_COLORS[0]
      : ROUTE_COLORS[(idx % 2) + 1];
    return {
      label: `${route.name} (Usually ${Math.round(route.p50_min)} min, up to ${Math.round(route.p95_min)} min)`,
      data: route.distribution_bins,
      borderColor: palette.border,
      backgroundColor: palette.fill,
      borderWidth: route.is_recommended ? 2.6 : 2,
      fill: true,
      tension: 0.38,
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
          font: { family: 'Inter, sans-serif', size: 12 },
        },
      },
      tooltip: {
        backgroundColor: isDark ? 'rgba(16, 20, 32, 0.95)' : 'rgba(45, 28, 35, 0.94)',
        titleColor: '#f8fafc',
        bodyColor: '#e8ecf4',
        borderColor: 'rgba(166, 68, 99, 0.35)',
        borderWidth: 1,
        callbacks: {
          label: (ctx) => `${ctx.dataset.label.split(' (')[0]}: ${ctx.parsed.y.toFixed(1)}% chance`,
        },
      },
    },
    scales: {
      x: {
        grid: { color: gridColor },
        ticks: { color: tickColor, maxTicksLimit: 10 },
        title: {
          display: true,
          text: 'Trip Duration (Minutes)',
          color: tickColor,
          font: { size: 11 },
        },
      },
      y: {
        grid: { color: gridColor },
        ticks: {
          color: tickColor,
          callback: (val) => `${val}%`,
        },
        title: {
          display: true,
          text: 'Likelihood',
          color: tickColor,
          font: { size: 11 },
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
