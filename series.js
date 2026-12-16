for (const part of document.querySelectorAll('.article-part')) {
  const summary = part.querySelector('summary');
  let previewing = false;

  summary.addEventListener('pointerenter', event => {
    if (event.pointerType === 'mouse' && !part.open) {
      previewing = true;
      part.open = true;
    }
  });

  part.addEventListener('pointerleave', () => {
    if (previewing && !part.querySelector('.article-links :focus')) {
      previewing = false;
      part.open = false;
    }
  });

  part.addEventListener('focusout', event => {
    if (previewing && !part.matches(':hover') && !part.contains(event.relatedTarget)) {
      previewing = false;
      part.open = false;
    }
  });

  summary.addEventListener('click', event => {
    if (previewing) {
      event.preventDefault();
      previewing = false;
    }
  });
}
