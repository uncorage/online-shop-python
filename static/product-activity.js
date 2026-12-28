document.querySelectorAll('[data-product-dialog]').forEach(row => {
  const dialog = document.getElementById(row.dataset.productDialog);
  const opener = row.querySelector('button');
  const toggle = dialog.querySelector('[data-show-activity]');
  const form = dialog.querySelector('.activity-form');

  row.addEventListener('click', event => {
    if (event.target.closest('a, form, input, select')) return;
    dialog.showModal();
  });
  toggle.addEventListener('click', () => {
    form.hidden = false;
    toggle.setAttribute('aria-expanded', 'true');
    form.querySelector('select').focus();
  });
  dialog.addEventListener('close', () => {
    form.hidden = true;
    toggle.setAttribute('aria-expanded', 'false');
    opener.focus();
  });
  dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right ||
        event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
  });
});
