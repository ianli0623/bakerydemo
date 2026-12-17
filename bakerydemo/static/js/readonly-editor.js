(() => {
  const root = document.querySelector('[data-read-only-editor]');
  if (!root) return;

  const freezeInputs = () => {
    root
      .querySelectorAll('input:not([type="hidden"]), textarea')
      .forEach((input) => {
        if (['checkbox', 'radio', 'file'].includes(input.type)) {
          input.disabled = true;
        } else {
          input.readOnly = true;
        }
      });
    root.querySelectorAll('select').forEach((select) => {
      select.disabled = true;
    });
    root.querySelectorAll('[contenteditable="true"]').forEach((editor) => {
      editor.contentEditable = 'false';
      editor.setAttribute('aria-readonly', 'true');
    });
    root.querySelectorAll('button').forEach((button) => {
      const label = `${button.getAttribute('aria-label') || ''} ${button.title || ''}`;
      const navigates =
        button.getAttribute('role') === 'tab' ||
        button.classList.contains('w-panel__toggle') ||
        /preview|預覽/i.test(label);
      if (!navigates) button.disabled = true;
    });
    root.querySelectorAll('[draggable="true"]').forEach((handle) => {
      handle.draggable = false;
    });
  };

  root.addEventListener('submit', (event) => event.preventDefault());
  root.addEventListener('dragstart', (event) => event.preventDefault());
  freezeInputs();
  new MutationObserver(freezeInputs).observe(root, {
    childList: true,
    subtree: true,
  });
})();
