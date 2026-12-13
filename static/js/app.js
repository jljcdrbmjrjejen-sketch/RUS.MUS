// «Резонанс» — небольшие улучшения интерфейса.

// Закрываем выпадающие меню при клике вне них.
document.addEventListener('click', (event) => {
  document.querySelectorAll('details.user-menu[open], details.burger[open]').forEach((details) => {
    if (!details.contains(event.target)) details.removeAttribute('open');
  });
});

// Escape закрывает меню.
document.addEventListener('keydown', (event) => {
  if (event.key === 'Escape') {
    document.querySelectorAll('details[open]').forEach((details) => details.removeAttribute('open'));
  }
});

// Плавно убираем уведомления-вспышки.
document.querySelectorAll('.flash').forEach((flash) => {
  window.setTimeout(() => {
    flash.style.transition = 'opacity .5s, transform .5s';
    flash.style.opacity = '0';
    flash.style.transform = 'translateY(-4px)';
    window.setTimeout(() => flash.remove(), 550);
  }, 6500);
});

// Ctrl/Cmd + Enter отправляет форму из текстового поля.
document.querySelectorAll('textarea').forEach((textarea) => {
  textarea.addEventListener('keydown', (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') {
      const form = textarea.closest('form');
      if (form) form.requestSubmit();
    }
  });
});

// Битая обложка внешнего результата: убираем картинку, остаётся золотой плейсхолдер.
document.querySelectorAll('.search-result__cover img').forEach((img) => {
  const drop = () => img.remove();
  img.addEventListener('error', drop);
  if (img.complete && img.naturalWidth === 0) drop();
});

// 30-секундные превью из результатов поиска.
const previewAudio = document.getElementById('preview-audio');
if (previewAudio) {
  const clearPreview = () => {
    document.querySelectorAll('.js-preview.is-playing').forEach((button) => {
      button.classList.remove('is-playing');
    });
  };
  document.addEventListener('click', (event) => {
    const button = event.target.closest('.js-preview');
    if (!button || !button.dataset.preview) return;
    const url = button.dataset.preview;
    if (previewAudio.dataset.url === url && !previewAudio.paused) {
      previewAudio.pause();
      button.classList.remove('is-playing');
      return;
    }
    clearPreview();
    previewAudio.dataset.url = url;
    previewAudio.src = url;
    previewAudio.play().then(() => button.classList.add('is-playing')).catch(() => {});
  });
  previewAudio.addEventListener('ended', clearPreview);
}
