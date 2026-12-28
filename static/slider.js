document.querySelectorAll('[data-slider]').forEach(slider => {
  const slides = [...slider.querySelectorAll('.slide')];
  if (slides.length < 2) return;
  const count = slider.querySelector('[data-count]');
  const pause = slider.querySelector('[data-pause]');
  let current = 0;
  let timer;
  let paused = false;

  function show(index) {
    current = (index + slides.length) % slides.length;
    slides.forEach((slide, i) => {
      const active = i === current;
      slide.classList.toggle('is-active', active);
      slide.inert = !active;
      if (active) slide.removeAttribute('aria-hidden');
      else slide.setAttribute('aria-hidden', 'true');
    });
    count.textContent = (current + 1) + ' / ' + slides.length;
  }

  function restart() {
    clearInterval(timer);
    if (!paused && !document.hidden) timer = setInterval(() => show(current + 1), 3000);
  }

  slider.querySelector('[data-prev]').addEventListener('click', () => { show(current - 1); restart(); });
  slider.querySelector('[data-next]').addEventListener('click', () => { show(current + 1); restart(); });
  pause.addEventListener('click', () => {
    paused = !paused;
    pause.textContent = paused ? 'Пуск' : 'Пауза';
    pause.setAttribute('aria-label', paused ? 'Запустить слайдер' : 'Приостановить слайдер');
    restart();
  });
  document.addEventListener('visibilitychange', restart);
  show(0);
  restart();
});
