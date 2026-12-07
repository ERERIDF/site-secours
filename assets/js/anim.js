/* Animations légères : apparition au défilement, barre de collections. */
(function () {
  var reduit = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  var anim = !reduit && 'IntersectionObserver' in window;
  if (anim) document.documentElement.classList.add('anim');
  var CIBLES = '.sec .titre-sec,.sec>.wrap>h2,.une,.cartes>*,.res,.encarts>*,.couvs>li,.fiches>li,.liste-actus>li,.plan>div,.agenda-court>li,.agenda>li';
  document.addEventListener('DOMContentLoaded', function () {
    // Agenda : on retire les rendez-vous passés (date du jour du visiteur)
    var auj = new Date(); var iso = auj.getFullYear() + '-' + String(auj.getMonth() + 1).padStart(2, '0') + '-' + String(auj.getDate()).padStart(2, '0');
    document.querySelectorAll('.rdv[data-fin]').forEach(function (li) { if (li.getAttribute('data-fin') < iso) li.remove(); });
    // Ateliers et séances datés : passés automatiquement en « passé » le lendemain de leur date
    document.querySelectorAll('.eep-c[data-date]').forEach(function (c) {
      var l = c.querySelector('a'); if (!l || c.getAttribute('data-date') >= iso) return;
      var x = document.createElement('span'); x.className = 'eep-x'; while (l.firstChild) x.appendChild(l.firstChild); c.replaceChild(x, l);
    });
    document.querySelectorAll('.date-c[data-date]').forEach(function (c) { if (c.getAttribute('data-date') < iso) c.classList.add('passe'); });
    document.querySelectorAll('.mois-agenda').forEach(function (m) { if (!m.querySelector('.rdv')) m.remove(); });
    var vide = document.getElementById('agenda-vide'); if (vide && !document.querySelector('.agenda .rdv')) vide.hidden = false;
    var bande = document.querySelector('.prochains'); if (bande && !bande.querySelector('.rdv')) bande.hidden = true;
    // Bouton de la lettre d'information : il apparaît après un peu de défilement, sauf sur la page de la lettre
    var flot = document.querySelector('.flottant');
    if (flot) {
      if (/\/newsletter\/?$/.test(location.pathname)) flot.remove();
      else {
        var majFlot = function () { flot.classList.toggle('visible', window.scrollY > 250 || document.documentElement.scrollHeight <= innerHeight + 300); };
        window.addEventListener('scroll', majFlot, { passive: true }); majFlot();
      }
    }
    if (anim) {
      var els = document.querySelectorAll(CIBLES);
      els.forEach(function (el) {
        var i = Array.prototype.indexOf.call(el.parentNode.children, el);
        el.style.setProperty('--i', Math.min(i, 6));
      });
      var io = new IntersectionObserver(function (entrees) {
        entrees.forEach(function (e) {
          if (e.isIntersecting) { e.target.classList.add('vu'); io.unobserve(e.target); }
        });
      }, { rootMargin: '0px 0px -40px 0px', threshold: 0 });
      els.forEach(function (el) { io.observe(el); });
      // sécurité : tout afficher si quelque chose reste caché (impression, navigateur capricieux)
      window.addEventListener('beforeprint', function () { els.forEach(function (el) { el.classList.add('vu'); }); });
    }
    // Barre de collections : collection en cours mise en évidence
    var barre = document.querySelector('nav.collections');
    if (barre && 'IntersectionObserver' in window) {
      var liens = {};
      barre.querySelectorAll('a').forEach(function (a) { liens[a.getAttribute('href').slice(1)] = a; });
      var obs = new IntersectionObserver(function (entrees) {
        entrees.forEach(function (e) {
          if (e.isIntersecting && liens[e.target.id]) {
            barre.querySelectorAll('a.actif').forEach(function (a) { a.classList.remove('actif'); });
            liens[e.target.id].classList.add('actif');
            var ul = barre.querySelector('ul'); if (ul.scrollWidth > ul.clientWidth) ul.scrollTo({ left: liens[e.target.id].offsetLeft - 16, behavior: 'smooth' });
          }
        });
      }, { rootMargin: '-30% 0px -60% 0px' });
      document.querySelectorAll('.collection[id]').forEach(function (s) { obs.observe(s); });
    }
  });
})();
