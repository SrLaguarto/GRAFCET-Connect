function elegirIdioma(lista) {
  for (const tag of lista) {
    const code = String(tag || '').trim().toLowerCase().split(/[-_]/)[0];
    if (['es','ca','gl','eu','ast','an'].includes(code)) return 'es';
    if (['en','fr','de','it','pl'].includes(code)) return code;
    if (code === 'pt') return 'pt-br';
    if (code === 'zh') return 'zh-cn';
  }
  return 'en';
}
(() => {
  if (/bot|crawl|spider/i.test(navigator.userAgent)) return;
  const url = new URL(location.href);
  const current = document.documentElement.lang.toLowerCase();
  // Search results can point to any translation. Keep explicit shared links intact.
  let google = false;
  try {
    google = /^(?:www[.])?google[.](?:[a-z]{2,3}|(?:com|co)[.][a-z]{2})$/.test(new URL(document.referrer).hostname);
  } catch {}
  if (!google && current !== 'es') return;
  if (current === 'es' && url.searchParams.get('lang') === 'es') {
    url.searchParams.delete('lang');
    history.replaceState(history.state,'',url);
    return;
  }
  const browser = navigator.language || navigator.languages?.[0] || '';
  let chosen;
  try { chosen = JSON.parse(localStorage.getItem('gc-idioma-v2')); } catch {}
  const lang = !google && chosen?.browser === browser && ['es','en','fr','de','it','pl','pt-br','zh-cn'].includes(chosen.lang)
    ? chosen.lang : elegirIdioma([browser,...(navigator.languages || [])]);
  if (lang === current) return;
  url.pathname = lang === 'es' ? '/' : '/'+lang+'/';
  if (lang === 'es') url.searchParams.set('lang','es');
  location.replace(url.href);
})();
