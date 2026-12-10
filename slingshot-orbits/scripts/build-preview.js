// The game is written as a claude.ai artifact page: src/slingshot-orbits.html has no <!doctype>, <html>, <head> or <body>,
// because the artifact host wraps it in that skeleton when it is published. This script adds the same skeleton, so the
// game can be opened straight from disk in any browser:  node scripts/build-preview.js  →  dist/index.html
const fs = require('fs'), path = require('path');
const root = path.join(__dirname, '..'), src = fs.readFileSync(path.join(root, 'src', 'slingshot-orbits.html'), 'utf8');
const reset = ':root{color-scheme:light;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}'
  + 'body{margin:0;font:14px/1.4 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}img{max-width:100%}[hidden]{display:none!important}';
const cut = src.indexOf('<style>'), head = src.slice(0, cut), body = src.slice(cut);   // <title>, <meta> and <link> lines go in <head>
const page = '<!doctype html><html><head><meta charset=utf8><meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover">'
  + `${head}<style>${reset}</style></head><body>${body}</body></html>`;
fs.mkdirSync(path.join(root, 'dist'), { recursive: true });
fs.writeFileSync(path.join(root, 'dist', 'index.html'), page);
console.log(`dist/index.html written (${(page.length / 1024).toFixed(0)} KB). Open it in a browser.`);
