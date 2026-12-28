const categorySelect = document.getElementById('category-select');
const newCategoryField = document.getElementById('new-category-field');
if (categorySelect && newCategoryField) {
  const input = newCategoryField.querySelector('input');
  function updateCategoryField() {
    const isNew = categorySelect.value === '__new__';
    newCategoryField.hidden = !isNew;
    input.required = isNew;
  }
  categorySelect.addEventListener('change', updateCategoryField);
  updateCategoryField();
}
