"""Rebuild the two clients' MIT dependency backports (Python 3.11+)."""
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tarfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
PINS = {
    'vue': ('2.7.16', '4f17d3265ff02a297224db426cc6a36c168b7f788f67de9440823432c75e3bd9'),
    'vue-template-compiler': ('2.7.16', 'edc29b7d2abb4fc76c862f58c17bcab80fab319dcfba578ca0aa0b66b1e68981'),
    '@vue/compiler-sfc': ('2.7.16', 'e646a601c3a2cc0e16387344a7f390a27b385d54855e37ac2a9d2f9aaf743cfa'),
    'vuetify': ('2.7.2', '1af792d8ec6862cd9f056ce3ab5d9fb7dcf6edaa27fa9418c7b798d586322fd4'),
    'vue-i18n': ('8.28.2', '44bf22fa4413dbc7618614c02f9f00d6bacaecfa8ac4735b3c427edbad38ea32'),
    'vue-echarts': ('7.0.3', 'a27dfc71a8674497aed74eab31d5919759557efe61975cdaa1f421cc0e861046'),
}


def replace(text, old, new):
    if old not in text:
        raise ValueError(old)
    return text.replace(old, new)


def compiler(s):
    # Only search for the closing tag. Matching the body from each possible
    # start position makes a missing terminator disproportionately expensive.
    tag = 'stackedTag_1' if 'reCache[stackedTag_1]' in s else 'stackedTag'
    old = r"new RegExp('([\\s\\S]*?)(</' + TAG + '[^>]*>)', 'i')"
    new = r"new RegExp('</' + TAG, 'i')"
    s = replace(s, old.replace('TAG', tag), new.replace('TAG', tag))
    start = s.index('html.replace(reStackedTag,')
    end = s.index('function (all, text, endTag)', start)
    s = s[:start] + 'consumeRawText(html, reStackedTag, ' + s[end:]
    s += """
function consumeRawText(html, close, consume) {
    var offset = html.search(close);
    if (offset < 0) return html;
    var end = html.indexOf('>', offset);
    if (end < 0) return html;
    return consume(html.slice(0, end + 1), html.slice(0, offset),
                   html.slice(offset, end + 1)) + html.slice(end + 1);
}
"""
    for key in ('staticClass', 'classBinding', 'staticStyle', 'styleBinding'):
        s = replace(s, 'if (el.' + key + ')',
                    "if (Object.prototype.hasOwnProperty.call(el, '" + key +
                    "') && el." + key + ")")
    return s


def vuetify(s):
    if 'function mergeDeep(' in s:
        i = s.index('function mergeDeep(')
        j = s.index(' in target) {', i) + len(' in target) {')
        s = s[:j] + """
    if (!Object.prototype.hasOwnProperty.call(target, key) ||
        key === '__proto__' || key === 'constructor' || key === 'prototype') continue;
""" + s[j:]
        s = replace(s, 'sourceProperty = source[key];',
                    'sourceProperty = Object.prototype.hasOwnProperty.call(source, key) ? source[key] : undefined;')
    if 'innerHTML: this.date' in s:
        s = replace(s, "innerHTML: this.date || '&nbsp;'",
                    r"textContent: this.date || '\u00a0'")
    return s


def i18n(s):
    guard = """
  if (typeof locale !== 'string' || locale === 'prototype' ||
      Object.prototype.hasOwnProperty.call(Object.prototype, locale)) {
    throw new TypeError('Invalid locale key');
  }
"""
    s, count = re.subn(r'((?:set|merge)(?:LocaleMessage|DateTimeFormat|NumberFormat)\s*\(locale, [a-z]+\) \{)',
                       lambda m: m[1] + guard, s)
    if count != 6:
        raise ValueError(count)
    s = replace(s, 'if (hasOwn(source, key)) {',
                """if (hasOwn(source, key) && key !== '__proto__' &&
            key !== 'prototype' && key !== 'constructor') {""")
    return replace(s, 'merge(output[key], source[key])',
                   'merge(hasOwn(output, key) ? output[key] : undefined, source[key])')


def rebuild(name, version, digest):
    slug = name.split('/')[-1]
    source = f'https://registry.npmjs.org/{name}/-/{slug}-{version}.tgz'
    data = (Path(sys.argv[1], name.replace('/', '-') + '.tar.gz').read_bytes()
            if len(sys.argv) > 1 else urlopen(source, timeout=90).read())
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(source)
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        files = {m.name[8:]: archive.extractfile(m).read()
                 for m in archive if m.isfile() and m.name.startswith('package/')}
    meta = json.loads(files['package.json'])
    assert meta['name'] == name and meta['version'] == version
    meta['name'] = '@sonic-pad-local/' + slug
    meta['version'] = version + '+sonic.1'
    meta['private'] = True
    meta['upstream'] = {'url': source, 'sha256': digest}
    for key in ('devDependencies', 'scripts', 'publishConfig'):
        meta.pop(key, None)
    if name == 'vue-echarts':
        meta['peerDependencies']['echarts'] = '^6.1.0'
    if name == 'vue':
        meta['dependencies'].pop('@vue/compiler-sfc')
        meta['peerDependencies'] = {'@vue/compiler-sfc': '2.7.16'}
    for k in list(files):
        if k.endswith('.map') or k.startswith(('packages/', 'es5/')):
            del files[k]
            continue
        if k.startswith('src/') and (name != 'vuetify' or not k.endswith(('.scss', '.sass', '.css'))):
            del files[k]
            continue
        if not k.endswith('.js'):
            continue
        if k.endswith('.min.js') or k == 'dist/vue.common.prod.js':
            del files[k]
            continue
        s = files[k].decode()
        if 'reStackedTag' in s:
            s = compiler(s)
        if name == 'vuetify':
            s = vuetify(s)
        if name == 'vue-i18n' and k.startswith('dist/'):
            s = i18n(s)
        if name == 'vue-template-compiler' and k == 'index.js':
            s = replace(s, "require('./package.json').version",
                        "require('./package.json').version.split('+')[0]")
        files[k] = s.encode()
    if name == 'vue':
        files['dist/vue.common.prod.js'] = files['dist/vue.common.dev.js']
    files['package.json'] = (json.dumps(meta, indent=2) + '\n').encode()
    assert any(k.lower().startswith('license') for k in files)
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode='wb', mtime=0, filename='') as gz:
        with tarfile.open(fileobj=gz, mode='w') as tar:
            for k, body in sorted(files.items()):
                info = tarfile.TarInfo('package/' + k)
                info.size = len(body)
                tar.addfile(info, io.BytesIO(body))
    for project in ('fluidd_ys', 'mainsail_ys'):
        dest = ROOT / project / 'vendor'
        dest.mkdir(exist_ok=True)
        (dest / (slug + '-sonic.tgz')).write_bytes(buf.getvalue())


if __name__ == '__main__':
    for name, (version, digest) in PINS.items():
        print(name, flush=True)
        rebuild(name, version, digest)

