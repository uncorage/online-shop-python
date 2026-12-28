const slideForm = document.querySelector('.checkout');
if (slideForm) {
  [['title', 8], ['text', 20]].forEach(([name, limit]) => {
    const field = slideForm.elements[name];
    if (!field) return;
    const validate = () => {
      const words = field.value.trim().split(/\s+/).filter(Boolean).length;
      field.setCustomValidity(words > limit ? 'Максимум ' + limit + ' слов' : '');
    };
    field.addEventListener('input', validate);
    validate();
  });
}
