// Theme toggle with persistence
const toggle = document.getElementById('dark-toggle');
console.log('Resume Screener v3 loaded');

function applyTheme(theme) {
  if (theme === 'dark') {
    document.documentElement.classList.add('dark');
    document.body.classList.add('bg-slate-900', 'text-slate-100');
    document.body.classList.add('dark');
    // update icon/label
    const icon = document.getElementById('theme-icon');
    const label = document.getElementById('theme-label');
    if (icon) icon.innerHTML = '<path d="M21.17 15.17A9 9 0 1 1 8.83 2.83 7 7 0 0 0 21.17 15.17z"></path>';
    if (label) label.textContent = 'Dark';
  } else {
    document.documentElement.classList.remove('dark');
    document.body.classList.remove('bg-slate-900', 'text-slate-100');
    document.body.classList.remove('dark');
    // update icon/label
    const icon = document.getElementById('theme-icon');
    const label = document.getElementById('theme-label');
    if (icon) icon.innerHTML = '<circle cx="12" cy="12" r="4"></circle>';
    if (label) label.textContent = 'Light';
  }
}

// Initialize theme from localStorage
const stored = localStorage.getItem('theme');
const initialTheme = stored || (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
applyTheme(initialTheme);
localStorage.setItem('theme', initialTheme);

toggle && toggle.addEventListener('click', () => {
  const cur = localStorage.getItem('theme') || 'light';
  const next = cur === 'dark' ? 'light' : 'dark';
  applyTheme(next);
  localStorage.setItem('theme', next);
});
