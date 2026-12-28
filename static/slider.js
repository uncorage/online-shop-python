document.querySelectorAll('[data-slider]').forEach(slider => {
  const slides = [...slider.querySelectorAll('.slide')];
  const count = slider.querySelector('[data-count]');
  let current = 0;
  function show(index) {
    current = (index + slides.length) % slides.length;
    slides.forEach((slide, i) => { slide.hidden = i !== current; });
    if (count) count.textContent = (current + 1) + ' / ' + slides.length;
  }
  slider.querySelector('[data-prev]')?.addEventListener('click', () => show(current - 1));
  slider.querySelector('[data-next]')?.addEventListener('click', () => show(current + 1));
  show(0);
});
