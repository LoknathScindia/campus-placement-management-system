document.querySelectorAll('form').forEach((form) => {
  form.addEventListener('submit', () => {
    const submit = form.querySelector('button[type="submit"], input[type="submit"]');
    if (submit && form.dataset.confirmed !== 'true') submit.dataset.submitted = 'true';
  });
});
