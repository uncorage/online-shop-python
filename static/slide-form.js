const slideForm = document.querySelector('[data-word-error]');
if (slideForm) {
  [['title', 8], ['text', 20], ['title_en', 8], ['text_en', 20], ['title_tk', 8], ['text_tk', 20]].forEach(([name, limit]) => {
    const field = slideForm.elements[name];
    if (!field) return;
    const validate = () => {
      const words = field.value.trim().split(/\s+/).filter(Boolean).length;
      field.setCustomValidity(words > limit ? slideForm.dataset.wordError.replace('{limit}', limit) : '');
    };
    field.addEventListener('input', validate);
    validate();
  });
}
