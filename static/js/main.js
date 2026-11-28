// StockManager — interactions de l'interface
(function () {
    'use strict';

    const store = {
        get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
        set(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* stockage indisponible */ } },
    };
    const isDesktop = () => window.matchMedia('(min-width: 992px)').matches;

    /* ---------- Barre de progression en haut de page ---------- */
    const progress = document.getElementById('topProgress');
    function startProgress() {
        if (!progress) return;
        progress.style.opacity = '1';
        progress.style.width = '30%';
        setTimeout(() => { progress.style.width = '70%'; }, 200);
    }
    window.addEventListener('pageshow', () => {
        if (!progress) return;
        progress.style.width = '100%';
        setTimeout(() => { progress.style.opacity = '0'; progress.style.width = '0'; }, 300);
    });

    /* ---------- Notifications (toasts) ---------- */
    const toastStack = document.getElementById('toastStack');
    function dismissToast(el) {
        if (!el || el.classList.contains('hide')) return;
        el.classList.add('hide');
        el.addEventListener('animationend', () => el.remove(), { once: true });
    }
    function armToast(el) {
        const timer = setTimeout(() => dismissToast(el), 5000);
        el.querySelector('.close')?.addEventListener('click', () => { clearTimeout(timer); dismissToast(el); });
    }
    window.smToast = function (message, type = 'info') {
        if (!toastStack) return;
        const icons = { success: 'bi-check-circle-fill', danger: 'bi-x-circle-fill', error: 'bi-x-circle-fill', warning: 'bi-exclamation-triangle-fill', info: 'bi-info-circle-fill' };
        const el = document.createElement('div');
        el.className = `toast-item toast-${type}`;
        el.innerHTML = `<i class="icon bi ${icons[type] || icons.info}"></i><div class="msg"></div><button class="close" aria-label="Fermer"><i class="bi bi-x-lg"></i></button><div class="bar"></div>`;
        el.querySelector('.msg').textContent = message;
        toastStack.appendChild(el);
        armToast(el);
    };

    /* ---------- Compteur animé ---------- */
    const nf = new Intl.NumberFormat('fr-FR');
    window.smCountUp = function (el, target, duration = 900) {
        const start = parseFloat(el.dataset.current || '0') || 0;
        target = Number(target) || 0;
        el.dataset.current = target;
        if (start === target) { el.textContent = nf.format(target); return; }
        const t0 = performance.now();
        const step = (now) => {
            const p = Math.min((now - t0) / duration, 1);
            const eased = 1 - Math.pow(1 - p, 3);
            el.textContent = nf.format(Math.round(start + (target - start) * eased));
            if (p < 1) requestAnimationFrame(step);
        };
        requestAnimationFrame(step);
    };

    /* ---------- Fenêtre de confirmation ---------- */
    let confirmModal, confirmResolve;
    function ensureConfirmModal() {
        if (confirmModal) return confirmModal;
        const wrap = document.createElement('div');
        wrap.innerHTML = `
        <div class="modal fade" tabindex="-1" id="smConfirm">
          <div class="modal-dialog modal-dialog-centered modal-sm">
            <div class="modal-content border-0" style="border-radius:16px;overflow:hidden">
              <div class="modal-body text-center p-4">
                <div class="mx-auto mb-3 d-flex align-items-center justify-content-center" style="width:56px;height:56px;border-radius:16px;background:rgba(99,102,241,.12);color:#4F46E5;font-size:1.5rem">
                  <i class="bi bi-question-lg"></i>
                </div>
                <h6 class="fw-bold mb-1">Confirmation</h6>
                <p class="text-muted small mb-4" data-msg></p>
                <div class="d-flex gap-2">
                  <button type="button" class="btn btn-outline-secondary flex-fill" data-bs-dismiss="modal">Annuler</button>
                  <button type="button" class="btn btn-primary flex-fill" data-ok>Confirmer</button>
                </div>
              </div>
            </div>
          </div>
        </div>`;
        document.body.appendChild(wrap.firstElementChild);
        const el = document.getElementById('smConfirm');
        confirmModal = { el, bs: new bootstrap.Modal(el) };
        el.querySelector('[data-ok]').addEventListener('click', () => {
            const r = confirmResolve; confirmResolve = null;
            confirmModal.bs.hide();
            r && r(true);
        });
        el.addEventListener('hidden.bs.modal', () => { if (confirmResolve) { confirmResolve(false); confirmResolve = null; } });
        return confirmModal;
    }
    window.smConfirm = function (message) {
        const m = ensureConfirmModal();
        m.el.querySelector('[data-msg]').textContent = message;
        m.bs.show();
        return new Promise((resolve) => { confirmResolve = resolve; });
    };

    document.addEventListener('DOMContentLoaded', function () {
        /* ---------- Barre latérale ---------- */
        const sidebar = document.getElementById('sidebar');
        const main = document.getElementById('mainContent');
        const toggle = document.getElementById('sidebarToggle');
        const backdrop = document.getElementById('sidebarBackdrop');

        if (document.documentElement.classList.contains('sidebar-pre-collapsed') && sidebar) {
            sidebar.classList.add('collapsed');
            main.classList.add('expanded');
        }
        document.documentElement.classList.remove('sidebar-pre-collapsed');

        toggle?.addEventListener('click', () => {
            if (isDesktop()) {
                const collapsed = sidebar.classList.toggle('collapsed');
                main.classList.toggle('expanded', collapsed);
                store.set('sm-sidebar', collapsed ? 'collapsed' : 'open');
            } else {
                sidebar.classList.toggle('mobile-open');
            }
        });
        backdrop?.addEventListener('click', () => sidebar.classList.remove('mobile-open'));

        /* ---------- Toasts du serveur ---------- */
        toastStack?.querySelectorAll('.toast-item').forEach(armToast);

        /* ---------- Apparition progressive des blocs ---------- */
        const revealables = document.querySelectorAll('main .card, main .welcome-banner');
        if ('IntersectionObserver' in window) {
            const io = new IntersectionObserver((entries) => {
                entries.forEach((entry) => {
                    if (entry.isIntersecting) {
                        entry.target.classList.add('in');
                        io.unobserve(entry.target);
                    }
                });
            }, { threshold: 0.05 });
            revealables.forEach((el, i) => {
                el.classList.add('reveal');
                el.style.transitionDelay = `${Math.min(i, 10) * 45}ms`;
                io.observe(el);
            });
            setTimeout(() => revealables.forEach((el) => el.classList.add('in')), 1500);
        }

        /* ---------- Compteurs ---------- */
        document.querySelectorAll('[data-countup]').forEach((el) => smCountUp(el, el.dataset.countup));

        /* ---------- Progression à la navigation ---------- */
        document.addEventListener('click', (e) => {
            const a = e.target.closest('a[href]');
            if (!a || a.target === '_blank' || e.ctrlKey || e.metaKey || e.shiftKey) return;
            const href = a.getAttribute('href');
            if (!href || href.startsWith('#') || href.startsWith('javascript:') || a.hasAttribute('data-bs-toggle')) return;
            if (/\/export\//.test(href)) return;
            startProgress();
        });

        /* ---------- Confirmations et boutons en chargement ---------- */
        document.querySelectorAll('form').forEach((form) => {
            form.addEventListener('submit', async (e) => {
                if (form.dataset.confirm && !form.dataset.confirmed) {
                    e.preventDefault();
                    if (await smConfirm(form.dataset.confirm)) {
                        form.dataset.confirmed = '1';
                        form.requestSubmit ? form.requestSubmit() : form.submit();
                    }
                    return;
                }
                if (e.defaultPrevented) return;
                startProgress();
                if ((form.method || '').toLowerCase() === 'post') {
                    const btn = form.querySelector('button[type="submit"], button:not([type])');
                    if (btn && !btn.disabled) {
                        btn.style.width = btn.offsetWidth + 'px';
                        btn.dataset.html = btn.innerHTML;
                        btn.innerHTML = '<span class="spinner-border"></span>';
                        setTimeout(() => { btn.disabled = true; }, 0);
                    }
                }
            });
        });
        window.addEventListener('pageshow', (e) => {
            if (!e.persisted) return;
            document.querySelectorAll('button[data-html]').forEach((b) => {
                b.innerHTML = b.dataset.html; b.disabled = false; b.style.width = '';
            });
        });

        /* ---------- Tri des colonnes ---------- */
        const parseCell = (txt) => {
            const t = txt.trim();
            const date = t.match(/^(\d{2})\/(\d{2})\/(\d{4})(?:\s+(\d{2}):(\d{2}))?/);
            if (date) return Number(`${date[3]}${date[2]}${date[1]}${date[4] || '00'}${date[5] || '00'}`);
            const num = t.replace(/[\s  ]/g, '').replace(',', '.').replace(/^[-+]?(?=\d)/, (m) => m);
            if (/^[-+]?\d+(\.\d+)?/.test(num)) return parseFloat(num);
            return t.toLowerCase();
        };
        document.querySelectorAll('main table.table').forEach((table) => {
            const tbody = table.tBodies[0];
            if (!tbody || table.hasAttribute('data-no-sort')) return;
            const rows = () => Array.from(tbody.rows).filter((r) => !r.querySelector('td[colspan]'));
            if (rows().length < 2) return;
            table.querySelectorAll('thead th').forEach((th, idx) => {
                if (!th.textContent.trim()) return;
                th.classList.add('sortable');
                th.addEventListener('click', () => {
                    const asc = !th.classList.contains('sort-asc');
                    table.querySelectorAll('thead th').forEach((h) => h.classList.remove('sort-asc', 'sort-desc'));
                    th.classList.add(asc ? 'sort-asc' : 'sort-desc');
                    const sorted = rows().sort((a, b) => {
                        const x = parseCell(a.cells[idx]?.innerText || '');
                        const y = parseCell(b.cells[idx]?.innerText || '');
                        if (typeof x === typeof y) return (x > y ? 1 : x < y ? -1 : 0) * (asc ? 1 : -1);
                        return (typeof x === 'number' ? -1 : 1) * (asc ? 1 : -1);
                    });
                    sorted.forEach((r) => tbody.appendChild(r));
                });
            });
        });

        /* ---------- Filtre instantané des tableaux ---------- */
        document.querySelectorAll('main input[name="q"]').forEach((input) => {
            const table = document.querySelector('main table.table');
            if (!table || !table.tBodies[0]) return;
            let emptyRow;
            const apply = () => {
                const term = input.value.trim().toLowerCase();
                let visible = 0;
                Array.from(table.tBodies[0].rows).forEach((r) => {
                    if (r === emptyRow || r.querySelector('td[colspan]')) return;
                    const match = !term || r.innerText.toLowerCase().includes(term);
                    r.classList.toggle('row-hidden', !match);
                    if (match) visible++;
                });
                if (!emptyRow) {
                    emptyRow = table.tBodies[0].insertRow();
                    const td = emptyRow.insertCell();
                    td.colSpan = table.tHead ? table.tHead.rows[0].cells.length : 1;
                    td.className = 'text-center text-muted py-4';
                    td.textContent = 'Aucun résultat sur cette page — appuyez sur Entrée pour chercher partout.';
                }
                emptyRow.classList.toggle('row-hidden', visible > 0 || !term);
            };
            let t;
            input.addEventListener('input', () => { clearTimeout(t); t = setTimeout(apply, 120); });
        });

        /* ---------- Tooltips Bootstrap ---------- */
        document.querySelectorAll('[title]').forEach((el) => {
            if (el.closest('.sidebar') && !(sidebar && sidebar.classList.contains('collapsed'))) return;
            if (el.matches('th, option, iframe')) return;
            try { new bootstrap.Tooltip(el, { trigger: 'hover' }); } catch (e) { /* ignorer */ }
        });
    });
})();
