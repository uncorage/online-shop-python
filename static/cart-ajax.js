const cartToast = document.getElementById('cart-toast');
let toastTimer;
function showCartMessage(message, form) {
  const dialogFeedback = form.closest('dialog')?.querySelector('[data-cart-feedback]');
  if (dialogFeedback) {
    dialogFeedback.textContent = message;
    return;
  }
  cartToast.textContent = message;
  cartToast.classList.add('visible');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => cartToast.classList.remove('visible'), 3000);
}

document.addEventListener('submit', async event => {
  const form = event.target.closest('.add-to-cart');
  if (!form || !window.fetch) return;
  event.preventDefault();
  const button = form.querySelector('button');
  if (button.disabled) return;
  button.disabled = true;
  try {
    const response = await fetch(form.action, {
      method: 'POST',
      body: new FormData(form),
      headers: { Accept: 'application/json' },
      credentials: 'same-origin'
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || cartToast.dataset.error);
    const count = document.querySelector('.cartlink span');
    if (count) count.textContent = result.count;
    showCartMessage(result.message, form);
  } catch (error) {
    showCartMessage(cartToast.dataset.error, form);
  } finally {
    button.disabled = false;
  }
});
