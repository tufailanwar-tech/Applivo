/* ========================================
   APPLIVO — Main Application JavaScript
   Scroll reveal, Radar filters, Live API, 
   Tabs, FAQ accordion, 3D bindings
   ======================================== */

document.addEventListener('DOMContentLoaded', () => {
  initScrollReveal();
  initFAQ();
  initNavToggle();
  initSkillBars();
  initMatchTabs();
  initRadarFilters();
  initCounterAnimation();
  initRobotHoverBindings();
  fetchLiveRadarJobs();
});

/* --- Scroll Reveal Observer --- */
function initScrollReveal() {
  const reveals = document.querySelectorAll('.reveal');
  const staggers = document.querySelectorAll('.stagger-child');
  
  reveals.forEach(el => el.classList.add('visible'));
  staggers.forEach((el, i) => {
    setTimeout(() => el.classList.add('visible'), Math.min(i * 30, 400));
  });

  const prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (prefersReduced) return;

  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add('visible');
        entry.target.querySelectorAll('.stagger-child').forEach((child, i) => {
          setTimeout(() => child.classList.add('visible'), i * 60);
        });
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.05, rootMargin: '60px 0px 60px 0px' });

  reveals.forEach(el => observer.observe(el));
}

/* --- FAQ Accordion --- */
function initFAQ() {
  document.querySelectorAll('.faq-question').forEach(btn => {
    btn.addEventListener('click', () => {
      const item = btn.closest('.faq-item');
      const wasOpen = item.classList.contains('open');
      document.querySelectorAll('.faq-item.open').forEach(el => el.classList.remove('open'));
      if (!wasOpen) item.classList.add('open');
    });
  });
}

/* --- Mobile Navigation Toggle --- */
function initNavToggle() {
  const toggle = document.querySelector('.nav-toggle');
  const links = document.querySelector('.nav-links');
  if (!toggle || !links) return;
  toggle.addEventListener('click', () => {
    links.classList.toggle('open');
  });
  links.querySelectorAll('a').forEach(a => {
    a.addEventListener('click', () => links.classList.remove('open'));
  });
}

/* --- Skill Progress Bars Animation --- */
function initSkillBars() {
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.querySelectorAll('.skill-bar-fill').forEach(bar => {
          const target = bar.getAttribute('data-width');
          setTimeout(() => { bar.style.width = target; }, 200);
        });
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.3 });

  document.querySelectorAll('.match-skills-list').forEach(el => observer.observe(el));
}

/* --- Match Insight Tabs --- */
function initMatchTabs() {
  const tabs = document.querySelectorAll('.match-tab-btn');
  tabs.forEach(tab => {
    tab.addEventListener('click', () => {
      tabs.forEach(t => t.classList.remove('active'));
      tab.classList.add('active');
    });
  });
}

/* --- Radar Filter Pills --- */
function initRadarFilters() {
  document.querySelectorAll('.radar-filter-pill').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.radar-filter-pill').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const filter = btn.getAttribute('data-filter');
      document.querySelectorAll('.radar-job-row').forEach(row => {
        const tags = row.getAttribute('data-tags') || '';
        if (filter === 'all' || tags.includes(filter)) {
          row.style.display = 'flex';
        } else {
          row.style.display = 'none';
        }
      });
    });
  });
}

/* --- Live Opportunity Radar API Fetch --- */
async function fetchLiveRadarJobs() {
  try {
    const res = await fetch('/api/jobs');
    if (!res.ok) return;
    const jobs = await res.json();
    if (!Array.isArray(jobs) || jobs.length === 0) return;

    const listEl = document.getElementById('radar-jobs-list');
    if (!listEl) return;

    // Pick top 3-4 jobs with highest score
    const topJobs = jobs.slice(0, 4);
    let html = '';
    const logoMap = { gitlab: '🦊', linear: '📐', notion: '📝', figma: '🎨', default: '💼' };

    topJobs.forEach(job => {
      const compKey = (job.company || '').toLowerCase();
      const logo = logoMap[compKey] || logoMap.default;
      const score = job.score ? Math.round((job.score / 10) * 100) : 90;
      const location = job.location || 'Remote • Full-time';
      const isHigh = score >= 85 ? 'high-match' : '';
      const isRemote = location.toLowerCase().includes('remote') ? 'remote' : '';
      const isFull = 'full-time';
      const tags = `all ${isHigh} ${isRemote} ${isFull}`.trim();

      html += `
        <div class="radar-job-row" data-tags="${tags}">
          <div class="radar-job-logo">${logo}</div>
          <div class="radar-job-info">
            <div class="radar-company">${job.company}</div>
            <div class="radar-role">${job.title}</div>
            <div class="radar-meta">${location}</div>
          </div>
          <div class="radar-match-badge">
            <span class="radar-match-num">${score}</span>
            <span class="radar-match-pct">%</span>
          </div>
        </div>
      `;
    });

    listEl.innerHTML = html;
  } catch (err) {
    // Graceful fallback to default curated HTML in index.html
    console.debug('Radar live API fallback active:', err);
  }
}

/* --- Number Counter Animation --- */
function initCounterAnimation() {
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        const el = entry.target;
        const target = parseInt(el.getAttribute('data-count'), 10);
        if (!isNaN(target)) {
          animateCounter(el, 0, target, 1100);
        }
        observer.unobserve(el);
      }
    });
  }, { threshold: 0.4 });

  document.querySelectorAll('[data-count]').forEach(el => observer.observe(el));
}

function animateCounter(el, start, end, duration) {
  const startTime = performance.now();
  const step = (now) => {
    const progress = Math.min((now - startTime) / duration, 1);
    const ease = 1 - Math.pow(1 - progress, 3);
    el.textContent = Math.round(start + (end - start) * ease);
    if (progress < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

/* --- Robot Companion Hover Interactions --- */
function initRobotHoverBindings() {
  const bind = (selector, type) => {
    document.querySelectorAll(selector).forEach(el => {
      el.addEventListener('mouseenter', () => {
        if (window.heroRobot) window.heroRobot.setHover(type);
      });
      el.addEventListener('mouseleave', () => {
        if (window.heroRobot) window.heroRobot.setHover(null);
      });
    });
  };

  bind('#hero-launch', 'launch');
  bind('.orbit-focus-card', 'launch');
  bind('.orbit-card', 'job-card');
  bind('.radar-job-row', 'job-card');
  bind('.match-insight-card', 'profile');
  bind('.app-form-card', 'application');
  bind('.flight-deck-card', 'job-card');
}
