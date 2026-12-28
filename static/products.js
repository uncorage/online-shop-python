const productDialog = document.getElementById('product-dialog');
if (productDialog) {
  const image = productDialog.querySelector('#gallery-image');
  const art = productDialog.querySelector('#gallery-art');
  const controls = productDialog.querySelector('.gallery-controls');
  const thumbs = productDialog.querySelector('.gallery-thumbs');
  let images = [];
  let current = 0;
  let opener = null;

  function showImage(index) {
    current = images.length ? (index + images.length) % images.length : 0;
    image.hidden = !images.length;
    art.toggleAttribute('hidden', !!images.length);
    if (images.length) image.src = images[current];
    productDialog.querySelector('[data-gallery-count]').textContent = (current + 1) + ' / ' + images.length;
    controls.hidden = images.length < 2;
    [...thumbs.children].forEach((button, i) => button.setAttribute('aria-pressed', String(i === current)));
  }

  function openProduct(card) {
    const product = JSON.parse(card.dataset.product);
    opener = card.querySelector('.product-open');
    productDialog.querySelector('[data-cart-feedback]').textContent = '';
    productDialog.querySelector('#product-dialog-title').textContent = product.name;
    productDialog.querySelector('[data-product-category]').textContent = product.category;
    productDialog.querySelector('[data-product-color]').textContent = product.color_label + ' · ' + product.color;
    productDialog.querySelector('[data-product-description]').textContent = product.description || product.no_description;
    productDialog.querySelector('[data-product-price]').textContent = product.price;
    productDialog.querySelector('#product-dialog-add').action = product.add_url;
    image.alt = product.name;
    art.querySelector('use').setAttribute('href', productDialog.dataset.symbolUrl + '#' + product.art);
    images = product.images;
    thumbs.replaceChildren();
    if (images.length > 1) images.forEach((src, index) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.setAttribute('aria-label', 'Фото ' + (index + 1));
      const thumbnail = document.createElement('img');
      thumbnail.src = src;
      thumbnail.alt = '';
      button.append(thumbnail);
      button.addEventListener('click', () => showImage(index));
      thumbs.append(button);
    });
    showImage(0);
    productDialog.showModal();
  }

  document.querySelectorAll('.product-card').forEach(card => {
    card.addEventListener('click', event => {
      if (event.target.closest('form, a, input')) return;
      openProduct(card);
    });
  });
  productDialog.querySelector('[data-gallery-prev]').addEventListener('click', () => showImage(current - 1));
  productDialog.querySelector('[data-gallery-next]').addEventListener('click', () => showImage(current + 1));
  productDialog.addEventListener('keydown', event => {
    if (images.length > 1 && (event.key === 'ArrowLeft' || event.key === 'ArrowRight')) {
      event.preventDefault();
      showImage(current + (event.key === 'ArrowRight' ? 1 : -1));
    }
  });
  productDialog.addEventListener('close', () => opener?.focus());
  productDialog.addEventListener('click', event => {
    if (event.target !== productDialog) return;
    const rect = productDialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right ||
        event.clientY < rect.top || event.clientY > rect.bottom) productDialog.close();
  });
}
