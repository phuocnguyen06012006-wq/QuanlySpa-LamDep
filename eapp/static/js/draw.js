function drawChart(data, labels, title, type = 'bar', idCtx = 'myChart') {
  const ctx = document.getElementById(idCtx);
  if (!ctx || typeof Chart === 'undefined') {
    return;
  }

  const palette = [
    'rgba(13, 110, 253, 0.75)',
    'rgba(25, 135, 84, 0.75)',
    'rgba(255, 193, 7, 0.80)',
    'rgba(220, 53, 69, 0.75)',
    'rgba(13, 202, 240, 0.75)',
    'rgba(108, 117, 125, 0.75)',
  ];
  const colors = labels.map((_, idx) => palette[idx % palette.length]);

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: { display: type === 'pie' },
    },
  };
  if (type === 'bar') {
    options.scales = {
      y: { beginAtZero: true },
    };
  }

  new Chart(ctx, {
    type: type,
    data: {
      labels: labels,
      datasets: [{
        label: title,
        data: data,
        borderWidth: 1,
        backgroundColor: colors,
      }],
    },
    options: options,
  });
}