/**
 * Scriptura v1  (formerly Christ City Aquamarine v5)
 * shared.js — constants and utilities used by overlay.html and display.html
 */

const FONTS = {
  fancy:     { family: "'Playfair Display', serif",   style: "italic", refFont: "'Outfit', sans-serif" },
  midway:    { family: "'Libre Baskerville', serif",  style: "normal", refFont: "'Libre Baskerville', serif" },
  modern:    { family: "'Montserrat', sans-serif",    style: "normal", refFont: "'Montserrat', sans-serif" },
  simple:    { family: "'Lato', sans-serif",          style: "normal", refFont: "'Lato', sans-serif" },
  cormorant: { family: "'Cormorant Garamond', serif", style: "italic", refFont: "'Outfit', sans-serif" },
  garamond:  { family: "'EB Garamond', serif",        style: "normal", refFont: "'EB Garamond', serif" },
  cinzel:    { family: "'Cinzel', serif",             style: "normal", refFont: "'Cinzel', serif" },
  raleway:   { family: "'Raleway', sans-serif",       style: "normal", refFont: "'Raleway', sans-serif" },
  josefin:   { family: "'Josefin Sans', sans-serif",  style: "normal", refFont: "'Josefin Sans', sans-serif" },
  crimson:   { family: "'Crimson Pro', serif",        style: "italic", refFont: "'Outfit', sans-serif" },
  spectral:  { family: "'Spectral', serif",           style: "normal", refFont: "'Spectral', serif" },
  custom:    { family: "'ChurchCustom', sans-serif",  style: "normal", refFont: "'ChurchCustom', sans-serif" },
  // Extended fonts
  merriweather:{ family: "'Merriweather', serif",     style: "normal", refFont: "'Merriweather', serif" },
  opensans:  { family: "'Open Sans', sans-serif",     style: "normal", refFont: "'Open Sans', sans-serif" },
  poppins:   { family: "'Poppins', sans-serif",       style: "normal", refFont: "'Poppins', sans-serif" },
  bitter:    { family: "'Bitter', serif",             style: "normal", refFont: "'Bitter', serif" },
  dmserif:   { family: "'DM Serif Display', serif",   style: "normal", refFont: "'Outfit', sans-serif" },
  inter:     { family: "'Inter', sans-serif",         style: "normal", refFont: "'Inter', sans-serif" },
  nunito:    { family: "'Nunito', sans-serif",        style: "normal", refFont: "'Nunito', sans-serif" },
  sourceserif:{ family: "'Source Serif 4', serif",    style: "normal", refFont: "'Source Serif 4', serif" },
};

const BOOK_NUMS = {
  "Genesis":1,"Exodus":2,"Leviticus":3,"Numbers":4,"Deuteronomy":5,
  "Joshua":6,"Judges":7,"Ruth":8,"1 Samuel":9,"2 Samuel":10,
  "1 Kings":11,"2 Kings":12,"1 Chronicles":13,"2 Chronicles":14,
  "Ezra":15,"Nehemiah":16,"Esther":17,"Job":18,"Psalms":19,"Proverbs":20,
  "Ecclesiastes":21,"Song of Solomon":22,"Isaiah":23,"Jeremiah":24,
  "Lamentations":25,"Ezekiel":26,"Daniel":27,"Hosea":28,"Joel":29,
  "Amos":30,"Obadiah":31,"Jonah":32,"Micah":33,"Nahum":34,
  "Habakkuk":35,"Zephaniah":36,"Haggai":37,"Zechariah":38,"Malachi":39,
  "Matthew":40,"Mark":41,"Luke":42,"John":43,"Acts":44,"Romans":45,
  "1 Corinthians":46,"2 Corinthians":47,"Galatians":48,"Ephesians":49,
  "Philippians":50,"Colossians":51,"1 Thessalonians":52,"2 Thessalonians":53,
  "1 Timothy":54,"2 Timothy":55,"Titus":56,"Philemon":57,"Hebrews":58,
  "James":59,"1 Peter":60,"2 Peter":61,"1 John":62,"2 John":63,
  "3 John":64,"Jude":65,"Revelation":66,
};

const BOLLS_TRANS = {
  "NIV":"NIV", "amp":"AMPC", "esv":"ESV", "nlt":"NLT", "nkjv":"NKJV",
  "nasb":"NASB", "msg":"MSG", "csb":"CSB", "rsv":"RSV", "asv":"ASV",
  "ylt":"YLT", "web":"WEB", "bsb":"BSB", "net":"NET", "cjb":"CJB",
  "isv":"ISV", "lsb":"LSB",
};
const GETBIBLE = {
  "NIV":"niv", "amp":"amp", "esv":"esv", "nlt":"nlt", "nkjv":"nkjv",
  "nasb":"nasb", "msg":"message", "asv":"asv", "ylt":"ylt", "web":"web",
};

// ── Colour helpers ──────────────────────────────────────────────────────────

function hexToRgba(hex, alpha) {
  // Normalise: accept 3-char (#abc → #aabbcc) and 6-char hex
  if (!hex || typeof hex !== 'string') return `rgba(10,9,8,${alpha})`;
  const h = hex.replace('#', '');
  const full = h.length === 3 ? h.split('').map(c => c+c).join('') : h;
  if (!/^[0-9a-fA-F]{6}$/.test(full)) return `rgba(10,9,8,${alpha})`;
  const r = parseInt(full.slice(0, 2), 16);
  const g = parseInt(full.slice(2, 4), 16);
  const b = parseInt(full.slice(4, 6), 16);
  return `rgba(${r},${g},${b},${alpha})`;
}

/** Returns the correct card background string respecting both color and opacity. */
function cardBg(cardColor, opacity /* 0–1 */) {
  const a = (opacity != null ? opacity : 0.82).toFixed(2);
  return cardColor ? hexToRgba(cardColor, parseFloat(a)) : `rgba(10,9,8,${a})`;
}

// ── Verse cache (localStorage) ──────────────────────────────────────────────

function cacheVerse(key, ref, text) {
  try {
    const c = JSON.parse(localStorage.getItem("ccc_verse_cache") || "{}");
    c[key] = { ref, text, ts: Date.now() };
    const keys = Object.keys(c);
    if (keys.length > 50) delete c[keys[0]];
    localStorage.setItem("ccc_verse_cache", JSON.stringify(c));
  } catch (e) {}
}

function getCachedVerse(key) {
  try {
    return JSON.parse(localStorage.getItem("ccc_verse_cache") || "{}")[key] || null;
  } catch {
    return null;
  }
}

// ── Verse fetcher ───────────────────────────────────────────────────────────

/**
 * Fetch verse text from the best available API, with offline cache fallback.
 * Returns { ref, text } or null if nothing could be loaded.
 */
/** Returns an AbortSignal that times out after `ms` milliseconds. */
function fetchSignal(ms) {
  const ctrl = new AbortController();
  setTimeout(() => ctrl.abort(), ms);
  return ctrl.signal;
}

const MAX_VERSE_RANGE = 30; // prevent accidental 500-request floods

async function fetchVerse(verse, trans) {
  const cacheKey   = verse + "|" + trans;
  const bollsTrans = BOLLS_TRANS[trans];
  const gbTrans    = GETBIBLE[trans];
  const m          = verse.match(/^(.+?)\s+(\d+):(\d+)(?:-(\d+))?$/);

  if ((bollsTrans || gbTrans) && m) {
    const bookNum = BOOK_NUMS[m[1].trim()];

    if (bookNum) {
      // 1. Try bolls.life (NIV, AMP, ESV, NLT, NKJV)
      if (bollsTrans) {
        try {
          const vStart = parseInt(m[3]);
          const vEnd   = Math.min(m[4] ? parseInt(m[4]) : vStart, vStart + MAX_VERSE_RANGE - 1);
          const reqs   = [];
          for (let v = vStart; v <= vEnd; v++)
            reqs.push(
              fetch(`https://bolls.life/get-verse/${bollsTrans}/${bookNum}/${m[2]}/${v}/`,
                    { signal: fetchSignal(8000) })
                .then(r => r.ok ? r.json() : null)
                .catch(() => null)
            );
          const results = await Promise.all(reqs);
          let text = "";
          for (const d of results)
            if (d && d.text) text += d.text.replace(/<[^>]+>/g, "").trim() + " ";
          if (text.trim()) {
            cacheVerse(cacheKey, verse, text.trim());
            return { ref: verse, text: text.trim() };
          }
        } catch (e) {}
      }

      // 2. Fallback: getbible.net
      if (gbTrans) {
        try {
          const r  = await fetch(
            `https://getbible.net/v2/${gbTrans}/${bookNum}/${m[2]}.json`,
            { signal: fetchSignal(8000) }
          );
          const d  = await r.json();
          const vs = d.verses || {};
          const vStart2 = parseInt(m[3]);
          const vEnd2   = Math.min(m[4] ? parseInt(m[4]) : vStart2, vStart2 + MAX_VERSE_RANGE - 1);
          let text = "";
          for (let v = vStart2; v <= vEnd2; v++)
            if (vs[String(v)]) text += (vs[String(v)].text || "").replace(/\*/g, "").trim() + " ";
          if (text.trim()) {
            cacheVerse(cacheKey, verse, text.trim());
            return { ref: verse, text: text.trim() };
          }
        } catch (e) {}
      }
    }
  }

  // 3. Fallback: bible-api.com (KJV, ASV)
  try {
    const r = await fetch(
      `https://bible-api.com/${encodeURIComponent(verse.trim())}?translation=${trans}`,
      { signal: fetchSignal(8000) }
    );
    const d = await r.json();
    if (d.text) {
      const result = { ref: d.reference || verse, text: d.text.trim() };
      cacheVerse(cacheKey, result.ref, result.text);
      return result;
    }
  } catch (e) {}

  // 4. Offline cache
  const cached = getCachedVerse(cacheKey);
  if (cached) return { ref: cached.ref, text: cached.text };

  return null;
}

// ── Logo helper (shared by both pages) ─────────────────────────────────────

let _logoObserverAttached = false;
function applyCustomLogo() {
  const logo = localStorage.getItem("ccc_custom_logo");
  if (!logo) return;
  document.querySelectorAll("img").forEach(img => {
    if (img.src && img.src.indexOf("logo.png") !== -1) img.src = logo;
  });
  if (_logoObserverAttached) return;   // only one observer per page ever
  _logoObserverAttached = true;
  new MutationObserver(mutations => {
    for (const m of mutations)
      for (const n of m.addedNodes)
        if (n.tagName === "IMG" && n.src && n.src.indexOf("logo.png") !== -1) n.src = logo;
  }).observe(document.body, { childList: true, subtree: true });
}
