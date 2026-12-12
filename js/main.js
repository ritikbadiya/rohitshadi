(function () {
  'use strict';

  // Wedding day in Indian Standard Time. Change these if the date changes.
  var WEDDING_START = new Date('2027-02-18T00:00:00+05:30').getTime();
  var WEDDING_END = new Date('2027-02-19T00:00:00+05:30').getTime();
  var SITE_URL = 'https://rohitwedsbulbul.badiya.in/';

  var reduceMotion = window.matchMedia &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------------------------------------------------------- countdown */
  var countdown = document.getElementById('countdown');
  var timer = null;

  function pad(n) { return n < 10 ? '0' + n : String(n); }

  function setNum(unit, value) {
    var el = countdown.querySelector('[data-unit="' + unit + '"]');
    if (el && el.textContent !== value) el.textContent = value;
  }

  function tick() {
    var now = Date.now();
    var diff = WEDDING_START - now;

    if (diff <= 0) {
      var msg = now < WEDDING_END
        ? 'Aaj shubh vivah hai! Today is the big day 🎉'
        : 'Happily married! Thank you for your blessings 🙏';
      countdown.innerHTML = '<p class="countdown-msg"></p>';
      countdown.firstChild.textContent = msg;
      if (timer) clearInterval(timer);
      return;
    }

    var s = Math.floor(diff / 1000);
    setNum('days', String(Math.floor(s / 86400)));
    setNum('hours', pad(Math.floor((s % 86400) / 3600)));
    setNum('minutes', pad(Math.floor((s % 3600) / 60)));
    setNum('seconds', pad(s % 60));
  }

  if (countdown) {
    tick();
    timer = setInterval(tick, 1000);
  }

  /* ---------------------------------------------------------- falling petals */
  var petals = document.querySelector('.petals');
  if (petals && !reduceMotion) {
    var colors = ['#f59e0b', '#f97316', '#fbbf24', '#ea580c', '#f43f5e'];
    var count = window.innerWidth < 700 ? 14 : 24;
    var setFall = function () {
      petals.style.setProperty('--fall', (petals.offsetHeight + 60) + 'px');
    };
    setFall();
    window.addEventListener('resize', setFall);

    for (var i = 0; i < count; i++) {
      var p = document.createElement('span');
      var inner = document.createElement('i');
      var fall = 9 + Math.random() * 10;
      p.className = 'petal';
      p.style.left = (Math.random() * 100) + '%';
      p.style.animationDuration = fall + 's';
      p.style.animationDelay = (-Math.random() * fall) + 's';
      inner.style.setProperty('--c', colors[i % colors.length]);
      inner.style.setProperty('--s', (8 + Math.random() * 8) + 'px');
      inner.style.animationDuration = (2.5 + Math.random() * 3) + 's';
      p.appendChild(inner);
      petals.appendChild(p);
    }
  }

  /* ---------------------------------------------------------- reveal on scroll */
  var reveals = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window && !reduceMotion) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add('visible');
          io.unobserve(entry.target);
        }
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });
    reveals.forEach(function (el) { io.observe(el); });
  } else {
    reveals.forEach(function (el) { el.classList.add('visible'); });
  }

  /* ---------------------------------------------------------- sharing */
  var shareUrl = /^https?:$/.test(location.protocol)
    ? location.origin + location.pathname
    : SITE_URL;

  var shareText =
    'You are warmly invited to the wedding of Rohit & Bulbul 💐\n' +
    '📅 Thursday, 18 February 2027\n' +
    '📍 Vaidai Garden, Makdon, Ujjain (M.P.)\n\n' +
    shareUrl;

  var wa = document.getElementById('share-wa');
  if (wa) wa.href = 'https://wa.me/?text=' + encodeURIComponent(shareText);

  var toast = document.getElementById('toast');
  var toastTimer = null;
  function showToast(text) {
    if (!toast) return;
    toast.textContent = text;
    toast.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toast.classList.remove('show'); }, 2200);
  }

  function fallbackCopy(text) {
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
    document.body.removeChild(ta);
    return ok;
  }

  var copyBtn = document.getElementById('copy-link');
  if (copyBtn) {
    copyBtn.addEventListener('click', function () {
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(shareUrl).then(
          function () { showToast('Invite link copied!'); },
          function () { showToast(fallbackCopy(shareUrl) ? 'Invite link copied!' : shareUrl); }
        );
      } else {
        showToast(fallbackCopy(shareUrl) ? 'Invite link copied!' : shareUrl);
      }
    });
  }
})();
