import React, { useMemo, useRef } from 'react';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  ArcElement,
  Title,
  Tooltip,
  Legend,
  Filler,
} from 'chart.js';
import { Bar, Line, Pie, Doughnut, Scatter } from 'react-chartjs-2';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  ArcElement,
  Title,
  Tooltip,
  Legend,
  Filler,
);

const NORMALIZE = (t) => {
  const v = (t || '').toString().toLowerCase();
  if (v === 'donut' || v === 'doughnut') return 'doughnut';
  if (v === 'pie') return 'pie';
  if (v === 'line') return 'line';
  if (v === 'scatter') return 'scatter';
  return 'bar';
};

function ChartRenderer({ chartData, expanded = false }) {
  const chartRef = useRef(null);

  const type = NORMALIZE(chartData?.type);

  const data = useMemo(() => {
    if (!chartData) return null;
    return {
      labels: chartData.labels || [],
      datasets: (chartData.datasets || []).map((ds) => ({ ...ds })),
    };
  }, [chartData]);

  const options = useMemo(() => {
    if (!chartData) return {};
    const horizontal = !!chartData.horizontal && type === 'bar';
    const stacked = !!chartData.stacked && type === 'bar';
    const axes = chartData.axes || {};
    const isPieLike = type === 'pie' || type === 'doughnut';

    const base = {
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 400 },
      plugins: {
        legend: {
          display: chartData.datasets?.length > 1 || isPieLike,
          position: 'top',
          labels: { boxWidth: 12, font: { size: 11 } },
        },
        title: {
          display: false,
        },
        tooltip: {
          intersect: false,
          mode: type === 'scatter' ? 'point' : 'index',
        },
      },
    };

    if (isPieLike || type === 'scatter') {
      if (type === 'scatter') {
        base.scales = {
          x: {
            type: 'linear',
            position: 'bottom',
            title: { display: !!axes.x, text: axes.x || '' },
          },
          y: {
            title: { display: !!axes.y, text: axes.y || '' },
          },
        };
      }
      return base;
    }

    base.indexAxis = horizontal ? 'y' : 'x';
    base.scales = {
      x: {
        stacked,
        title: { display: !!axes.x, text: horizontal ? (axes.y || '') : (axes.x || '') },
        ticks: { autoSkip: true, maxRotation: 40, minRotation: 0 },
        grid: { color: 'rgba(148, 163, 184, 0.15)' },
      },
      y: {
        stacked,
        beginAtZero: true,
        title: { display: !!axes.y, text: horizontal ? (axes.x || '') : (axes.y || '') },
        grid: { color: 'rgba(148, 163, 184, 0.15)' },
      },
    };
    return base;
  }, [chartData, type]);

  if (!chartData || !data) return null;

  const ChartComponent = (() => {
    switch (type) {
      case 'line': return Line;
      case 'pie': return Pie;
      case 'doughnut': return Doughnut;
      case 'scatter': return Scatter;
      default: return Bar;
    }
  })();

  return (
    <div
      className={`chartjs-canvas ${expanded ? 'expanded' : ''}`}
      style={{
        position: 'relative',
        height: expanded ? '80vh' : '320px',
        width: '100%',
      }}
    >
      <ChartComponent ref={chartRef} data={data} options={options} />
    </div>
  );
}

export function downloadChartCanvasAsImage(canvasEl, filename = 'chart') {
  if (!canvasEl) return false;
  try {
    const link = document.createElement('a');
    link.href = canvasEl.toDataURL('image/png', 1.0);
    link.download = `${filename}_${new Date().toISOString().slice(0, 10)}.png`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    return true;
  } catch (err) {
    console.error('Failed to export chart canvas:', err);
    return false;
  }
}

export default ChartRenderer;
