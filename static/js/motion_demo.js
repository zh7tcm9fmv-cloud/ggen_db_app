/**
 * Motion feel mock v6 — shortlist only (no morph / reorder / SVG).
 * Isolated /motion-demo only.
 */
import {
  animate,
  stagger,
  hover,
  press,
} from 'https://cdn.jsdelivr.net/npm/motion@12.23.12/+esm';

const EASE_ENTER = [0.05, 0.7, 0.1, 1];
const EASE_EXIT = [0.3, 0, 1, 1];
const EASE_STD = [0.2, 0, 0, 1];
const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

function dur(s) {
  return reduce ? Math.min(s, 0.01) : s;
}

function clearMotionInline(el) {
  if (!el) return;
  el.style.opacity = '';
  el.style.transform = '';
}

/* —— Filter chips —— */
hover('.md-chip', (el) => {
  if (reduce) return;
  animate(el, { scale: 1.04 }, { duration: dur(0.12), ease: EASE_STD });
  return () => animate(el, { scale: 1 }, { duration: dur(0.16), ease: EASE_STD });
});

press('.md-chip', (el) => {
  animate(el, { scale: 0.96 }, { duration: dur(0.08), ease: EASE_STD });
  return (_e, info) => {
    animate(el, { scale: 1 }, { type: reduce ? false : 'spring', stiffness: 520, damping: 28, duration: dur(0.2) });
    if (info && info.success) el.classList.toggle('is-on');
  };
});

/* —— Detail modal (JS owns opacity — CSS must not snap back to 0) —— */
const modalRoot = document.querySelector('#mdModal');
const wash = document.querySelector('#mdWash');
const card = document.querySelector('#mdModalCard');
const badges = Array.from(document.querySelectorAll('#mdModalBadges .md-badge'));
let modalOpen = false;

function prepModalEnter() {
  if (wash) {
    wash.style.opacity = '0';
  }
  if (card) {
    card.style.opacity = '0';
    card.style.transform = 'translateY(18px) scale(0.96)';
  }
  badges.forEach((b) => {
    b.style.opacity = '0';
    b.style.transform = 'translateY(8px)';
  });
}

async function openModal() {
  if (!modalRoot || modalOpen) return;
  modalOpen = true;
  prepModalEnter();
  modalRoot.classList.add('is-open');
  modalRoot.setAttribute('aria-hidden', 'false');

  if (reduce) {
    if (wash) wash.style.opacity = '1';
    if (card) {
      card.style.opacity = '1';
      card.style.transform = 'none';
    }
    badges.forEach((b) => {
      b.style.opacity = '1';
      b.style.transform = 'none';
    });
    return;
  }

  await animate(wash, { opacity: 1 }, { duration: dur(0.22), ease: EASE_ENTER }).finished;
  await animate(card, { opacity: 1, y: 0, scale: 1 }, { duration: dur(0.28), ease: EASE_ENTER }).finished;
  // Commit visible state so stylesheet can't fight Motion cleanup
  if (wash) wash.style.opacity = '1';
  if (card) {
    card.style.opacity = '1';
    card.style.transform = 'none';
  }
  await animate(
    badges,
    { opacity: 1, y: 0 },
    { delay: stagger(0.04), duration: dur(0.2), ease: EASE_ENTER }
  ).finished;
  badges.forEach((b) => {
    b.style.opacity = '1';
    b.style.transform = 'none';
  });
}

async function closeModal() {
  if (!modalRoot || !modalOpen) return;
  if (reduce) {
    modalRoot.classList.remove('is-open');
    modalRoot.setAttribute('aria-hidden', 'true');
    modalOpen = false;
    clearMotionInline(wash);
    clearMotionInline(card);
    badges.forEach(clearMotionInline);
    return;
  }
  await Promise.all([
    animate(wash, { opacity: 0 }, { duration: dur(0.18), ease: EASE_EXIT }).finished,
    animate(card, { opacity: 0, y: 12, scale: 0.97 }, { duration: dur(0.18), ease: EASE_EXIT }).finished,
  ]);
  modalRoot.classList.remove('is-open');
  modalRoot.setAttribute('aria-hidden', 'true');
  modalOpen = false;
  clearMotionInline(wash);
  clearMotionInline(card);
  badges.forEach(clearMotionInline);
}

document.querySelector('#mdOpenDetail')?.addEventListener('click', openModal);
document.querySelector('#mdCloseDetail')?.addEventListener('click', closeModal);
wash?.addEventListener('click', closeModal);

press('#mdOpenDetail', (el) => {
  animate(el, { scale: 0.97 }, { duration: dur(0.08) });
  return () => animate(el, { scale: 1 }, { type: reduce ? false : 'spring', stiffness: 500, damping: 30 });
});

/* —— Save toast —— */
const toastHost = document.querySelector('#mdToastHost');
document.querySelector('#mdSave')?.addEventListener('click', () => {
  if (!toastHost) return;
  const t = document.createElement('div');
  t.className = 'md-toast';
  t.textContent = 'Team saved';
  toastHost.appendChild(t);
  if (reduce) {
    setTimeout(() => t.remove(), 1800);
    return;
  }
  animate(t, { opacity: [0, 1], y: [16, 0], scale: [0.94, 1] }, { type: 'spring', stiffness: 480, damping: 26 });
  setTimeout(async () => {
    await animate(t, { opacity: 0, y: 8 }, { duration: dur(0.18), ease: EASE_EXIT }).finished;
    t.remove();
  }, 2000);
});

/* —— Nav underline + panel —— */
const PANELS = {
  characters: { title: 'Characters', body: 'Browse pilots — panel fades out, then back in.' },
  units: { title: 'Units', body: 'Browse kits — short opacity + y crossfade.' },
  supporters: { title: 'Supporters', body: 'Thin cyan underline only — no sliding pill.' },
};

const tabsRoot = document.querySelector('#mdUlineTabs');
const ulineTabs = Array.from(document.querySelectorAll('.md-uline-tab'));
const panel = document.querySelector('#mdPanel');
const underline = document.querySelector('#mdSharedUline');
let activeTab = 'characters';

function placeUnderline(tab, immediate) {
  if (!underline || !tabsRoot || !tab) return;
  const rootBox = tabsRoot.getBoundingClientRect();
  const box = tab.getBoundingClientRect();
  const x = box.left - rootBox.left + 10;
  const w = Math.max(24, box.width - 20);
  if (immediate || reduce) {
    underline.style.width = w + 'px';
    underline.style.transform = `translateX(${x}px)`;
    return;
  }
  animate(underline, { width: w, x }, { type: 'spring', stiffness: 420, damping: 34, mass: 0.65 });
}

async function setTab(name) {
  if (name === activeTab || !panel) return;
  activeTab = name;
  const next = document.querySelector(`.md-uline-tab[data-tab="${name}"]`);
  ulineTabs.forEach((t) => t.classList.toggle('is-on', t === next));
  placeUnderline(next);
  const data = PANELS[name];
  if (reduce) {
    panel.querySelector('h3').textContent = data.title;
    panel.querySelector('p').textContent = data.body;
    return;
  }
  await animate(panel, { opacity: 0, y: -8 }, { duration: dur(0.16), ease: EASE_EXIT }).finished;
  panel.querySelector('h3').textContent = data.title;
  panel.querySelector('p').textContent = data.body;
  await animate(panel, { opacity: [0, 1], y: [10, 0] }, { duration: dur(0.2), ease: EASE_ENTER }).finished;
}

ulineTabs.forEach((tab) => tab.addEventListener('click', () => setTab(tab.dataset.tab)));
placeUnderline(document.querySelector('.md-uline-tab.is-on'), true);
requestAnimationFrame(() => placeUnderline(document.querySelector('.md-uline-tab.is-on'), true));
window.addEventListener('resize', () => placeUnderline(document.querySelector('.md-uline-tab.is-on'), true));

/* —— Team slot add / remove —— */
const NAMES = ['Freedom', 'Strike', 'Barbatos', 'Unicorn', 'Aerial', 'Phenex'];
const slots = document.querySelector('#mdSlots');
let slotN = 0;

async function addSlot() {
  if (!slots || slots.children.length >= 5) return;
  const name = NAMES[slotN % NAMES.length];
  slotN += 1;
  const el = document.createElement('div');
  el.className = 'md-slot';
  el.innerHTML = `<span class="md-slot__name">${name}</span><button type="button" class="md-slot__x" aria-label="Remove">×</button>`;
  slots.appendChild(el);
  el.querySelector('.md-slot__x').addEventListener('click', async () => {
    if (reduce) {
      el.remove();
      return;
    }
    await animate(el, { opacity: 0, scale: 0.86, x: 12 }, { duration: dur(0.16), ease: EASE_EXIT }).finished;
    el.remove();
  });
  if (!reduce) {
    animate(el, { opacity: [0, 1], scale: [0.86, 1], y: [10, 0] }, { type: 'spring', stiffness: 460, damping: 28 });
  }
}

async function clearSlots() {
  if (!slots) return;
  const kids = Array.from(slots.children);
  if (!kids.length) return;
  if (reduce) {
    slots.innerHTML = '';
    return;
  }
  await animate(kids, { opacity: 0, y: 8 }, { delay: stagger(0.03), duration: dur(0.14), ease: EASE_EXIT }).finished;
  slots.innerHTML = '';
}

document.querySelector('#mdAddSlot')?.addEventListener('click', addSlot);
document.querySelector('#mdClearSlots')?.addEventListener('click', clearSlots);

/* —— CP count-up —— */
const cpEl = document.querySelector('#mdCpVal');
let cp = 128450;

function formatCp(n) {
  return Math.round(n).toLocaleString('en-US');
}

document.querySelector('#mdRollCp')?.addEventListener('click', () => {
  if (!cpEl) return;
  const from = cp;
  const to = 90000 + Math.floor(Math.random() * 160000);
  cp = to;
  if (reduce) {
    cpEl.textContent = formatCp(to);
    return;
  }
  animate(from, to, {
    duration: dur(0.55),
    ease: EASE_ENTER,
    onUpdate: (latest) => {
      cpEl.textContent = formatCp(latest);
    },
  });
  animate(cpEl, { scale: [1, 1.08, 1] }, { duration: dur(0.45), ease: EASE_STD });
});

/* —— Accordion —— */
document.querySelectorAll('[data-acc]').forEach((acc) => {
  const btn = acc.querySelector('.md-acc__btn');
  const panelEl = acc.querySelector('.md-acc__panel');
  const inner = acc.querySelector('.md-acc__inner');
  if (!btn || !panelEl || !inner) return;

  btn.addEventListener('click', async () => {
    const open = acc.classList.contains('is-open');
    if (open) {
      acc.classList.remove('is-open');
      if (reduce) {
        panelEl.style.height = '0px';
        return;
      }
      await animate(panelEl, { height: 0 }, { duration: dur(0.22), ease: EASE_EXIT }).finished;
    } else {
      acc.classList.add('is-open');
      const h = inner.scrollHeight;
      if (reduce) {
        panelEl.style.height = h + 'px';
        return;
      }
      panelEl.style.height = '0px';
      await animate(panelEl, { height: h }, { duration: dur(0.28), ease: EASE_ENTER }).finished;
      panelEl.style.height = 'auto';
    }
  });
});
