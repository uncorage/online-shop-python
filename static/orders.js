document.querySelectorAll('[data-order-dialog]').forEach(row => {
  const dialog = document.getElementById(row.dataset.orderDialog);
  const opener = row.querySelector('.order-open');
  const toggle = dialog.querySelector('[data-show-order-status]');
  const form = dialog.querySelector('.order-status-form');

  row.addEventListener('click', event => {
    if (event.target.closest('form, select, input, a')) return;
    dialog.showModal();
  });
  toggle.addEventListener('click', () => {
    form.hidden = false;
    toggle.setAttribute('aria-expanded', 'true');
    form.querySelector('select').focus();
  });
  dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right ||
        event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
  });
  dialog.addEventListener('close', () => {
    form.hidden = true;
    toggle.setAttribute('aria-expanded', 'false');
    opener.focus();
  });
});
