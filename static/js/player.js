// «Резонанс» — мини-плеер с очередью и продолжением между страницами.

(() => {
  const player = document.getElementById('player');
  const audio = document.getElementById('audio');
  if (!player || !audio) return;

  const els = {
    toggle: document.getElementById('player-toggle'),
    cover: document.getElementById('player-cover'),
    title: document.getElementById('player-title'),
    artist: document.getElementById('player-artist'),
    seek: document.getElementById('player-seek'),
    current: document.getElementById('player-current'),
    total: document.getElementById('player-total'),
    prev: document.getElementById('player-prev'),
    next: document.getElementById('player-next'),
    mute: document.getElementById('player-mute'),
    close: document.getElementById('player-close'),
  };

  const STORAGE_KEY = 'resonance.player.v1';
  const state = { queue: [], index: -1, track: null };
  let lastSaved = 0;

  const fmt = (seconds) => {
    if (!Number.isFinite(seconds) || seconds < 0) return '0:00';
    const m = Math.floor(seconds / 60);
    const s = Math.floor(seconds % 60);
    return `${m}:${String(s).padStart(2, '0')}`;
  };

  const initials = (title) => String(title || '')
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((word) => word[0])
    .join('')
    .toUpperCase() || '♪';

  const fromButton = (button) => ({
    id: Number(button.dataset.trackId),
    title: button.dataset.title || 'Без названия',
    artist: button.dataset.artist || 'Неизвестный исполнитель',
    cover: button.dataset.cover || 'noir',
    coverFile: button.dataset.coverFile || '',
  });

  const render = (track) => {
    els.title.textContent = track.title;
    els.artist.textContent = track.artist;
    if (track.coverFile) {
      els.cover.className = 'player__cover cover cover--sm cover--img';
      els.cover.replaceChildren();
      const img = document.createElement('img');
      img.src = `/media/${track.coverFile}`;
      img.alt = '';
      els.cover.appendChild(img);
    } else {
      els.cover.className = `player__cover cover cover--sm cover--${track.cover}`;
      els.cover.textContent = initials(track.title);
    }
    document.title = `${track.title} · ${track.artist} — Резонанс`;
    if ('mediaSession' in navigator) {
      navigator.mediaSession.metadata = new MediaMetadata({
        title: track.title,
        artist: track.artist,
        album: 'Резонанс',
      });
    }
  };

  const markButtons = () => {
    document.querySelectorAll('.js-play').forEach((button) => {
      const same = state.track && Number(button.dataset.trackId) === state.track.id;
      button.classList.toggle('is-current', Boolean(same));
      button.classList.toggle('is-playing', Boolean(same) && !audio.paused);
    });
  };

  const persist = () => {
    if (!state.track) return;
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify({
      track: state.track,
      queue: state.queue,
      index: state.index,
      time: audio.currentTime || 0,
      playing: !audio.paused && !audio.ended,
    }));
  };

  const updateTime = () => {
    const duration = Number.isFinite(audio.duration) ? audio.duration : 0;
    els.seek.max = duration || 0;
    els.seek.value = Math.min(audio.currentTime || 0, duration || 0);
    els.current.textContent = fmt(audio.currentTime);
    els.total.textContent = fmt(duration);
  };

  const load = (track, options = {}) => {
    const { autoplay = true, time = 0 } = options;
    state.track = track;
    player.hidden = false;
    player.classList.add('is-loading');
    document.body.classList.add('has-player');
    render(track);
    audio.src = `/audio/${track.id}`;
    audio.load();

    const onMeta = () => {
      if (time > 0) {
        audio.currentTime = Math.min(time, Math.max(0, (audio.duration || time) - 0.15));
      }
      updateTime();
    };
    audio.addEventListener('loadedmetadata', onMeta, { once: true });

    if (autoplay) {
      audio.play().catch(() => {
        player.classList.remove('is-loading');
        markButtons();
      });
    }
    markButtons();
    persist();
  };

  const step = (direction) => {
    if (!state.queue.length) return;
    let next = state.index + direction;
    if (next < 0) next = 0;
    if (next >= state.queue.length) next = state.queue.length - 1;
    state.index = next;
    load(state.queue[next]);
  };

  const queueFrom = (button) => {
    const list = button.closest('.track-list');
    const buttons = list ? [...list.querySelectorAll('.js-play')] : [button];
    return buttons.map(fromButton);
  };

  document.addEventListener('click', (event) => {
    const playButton = event.target.closest('.js-play');
    if (playButton) {
      event.preventDefault();
      const track = fromButton(playButton);
      if (state.track && state.track.id === track.id) {
        if (audio.paused) audio.play().catch(() => {});
        else audio.pause();
        return;
      }
      const queue = queueFrom(playButton);
      state.queue = queue;
      state.index = Math.max(0, queue.findIndex((item) => item.id === track.id));
      load(track);
      return;
    }

    const albumButton = event.target.closest('.js-play-album');
    if (albumButton) {
      event.preventDefault();
      const container = document.querySelector(albumButton.dataset.list || '');
      const first = container && container.querySelector('.js-play');
      if (first) first.click();
    }
  });

  els.toggle.addEventListener('click', () => {
    if (!state.track) return;
    if (audio.paused) audio.play().catch(() => {});
    else audio.pause();
  });

  els.prev.addEventListener('click', () => step(-1));
  els.next.addEventListener('click', () => step(1));

  els.mute.addEventListener('click', () => {
    audio.muted = !audio.muted;
    els.mute.classList.toggle('is-muted', audio.muted);
    els.mute.setAttribute('aria-label', audio.muted ? 'Включить звук' : 'Выключить звук');
  });

  els.close.addEventListener('click', () => {
    audio.pause();
    audio.removeAttribute('src');
    audio.load();
    player.hidden = true;
    player.classList.remove('is-playing', 'is-loading');
    document.body.classList.remove('has-player');
    sessionStorage.removeItem(STORAGE_KEY);
    state.track = null;
    state.queue = [];
    state.index = -1;
    markButtons();
  });

  els.seek.addEventListener('input', () => {
    if (Number.isFinite(audio.duration)) audio.currentTime = Number(els.seek.value);
  });

  audio.addEventListener('play', () => {
    player.classList.add('is-playing');
    els.toggle.setAttribute('aria-label', 'Пауза');
    markButtons();
  });

  audio.addEventListener('pause', () => {
    player.classList.remove('is-playing');
    els.toggle.setAttribute('aria-label', 'Воспроизвести');
    markButtons();
    persist();
  });

  audio.addEventListener('canplay', () => player.classList.remove('is-loading'));
  audio.addEventListener('loadedmetadata', updateTime);
  audio.addEventListener('timeupdate', () => {
    updateTime();
    const now = Date.now();
    if (now - lastSaved > 2000) {
      lastSaved = now;
      persist();
    }
  });

  audio.addEventListener('ended', () => {
    if (state.index < state.queue.length - 1) step(1);
    else markButtons();
  });

  document.addEventListener('keydown', (event) => {
    const tag = (event.target.tagName || '').toLowerCase();
    if (event.code === 'Space' && !['input', 'textarea', 'select', 'button'].includes(tag)) {
      if (!state.track) return;
      event.preventDefault();
      if (audio.paused) audio.play().catch(() => {});
      else audio.pause();
    }
  });

  window.addEventListener('pagehide', persist);

  // Восстанавливаем последний трек после перехода между страницами.
  try {
    const saved = JSON.parse(sessionStorage.getItem(STORAGE_KEY) || 'null');
    if (saved && saved.track) {
      state.queue = Array.isArray(saved.queue) && saved.queue.length ? saved.queue : [saved.track];
      state.index = Number.isInteger(saved.index) ? saved.index : 0;
      load(saved.track, { autoplay: Boolean(saved.playing), time: Number(saved.time) || 0 });
    }
  } catch {
    sessionStorage.removeItem(STORAGE_KEY);
  }
})();
