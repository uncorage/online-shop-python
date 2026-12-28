document.querySelectorAll('[data-order-dialog]').forEach(row => {
  const dialog = document.getElementById(row.dataset.orderDialog);
  const opener = row.querySelector('.order-open');
  row.addEventListener('click', event => {
    if (event.target.closest('form, select, input, a')) return;
    dialog.showModal();
  });
  dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right ||
        event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
  });
  dialog.addEventListener('close', () => opener.focus());
});
