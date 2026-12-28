document.querySelectorAll('[data-activity-dialog]').forEach(button => {
  const dialog = document.getElementById(button.dataset.activityDialog);
  button.addEventListener('click', () => dialog.showModal());
  dialog.addEventListener('close', () => button.focus());
  dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right ||
        event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
  });
});
