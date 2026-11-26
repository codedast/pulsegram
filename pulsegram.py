#!/usr/bin/env python3
# Pulsegram - a server heartbeat & reachability monitor that reports to Telegram.
# https://github.com/codedast/pulsegram  |  MIT License
"""Pulsegram - server heartbeat over Telegram

usage: pulsegram <command>

  setup        connect a Telegram bot (interactive)
  status       print the full report here (no Telegram)
  report       scan and send the report to Telegram
  speed        run a speed test and print it
  lang fa|en   switch language
  timers       (re)write systemd timers from the config
  uninstall    remove Pulsegram completely
  version      show version

internal: scan | watch | boot | listen
"""
import sys, os, re, json, time, socket, fcntl, getpass, secrets, datetime, subprocess, shutil, glob
import urllib.request, urllib.parse, urllib.error
from concurrent.futures import ThreadPoolExecutor
try:
    import zoneinfo
except ImportError:          # python < 3.9
    zoneinfo = None

VERSION = '1.0.0'
REPO = 'https://github.com/codedast/pulsegram'
ETC, VAR = '/etc/pulsegram', '/var/lib/pulsegram'
CONF = f'{ETC}/config.json'
STATE, SCAN, ALERT, CACHE, LOCK = (f'{VAR}/{n}' for n in
    ('watch.json', 'scan.json', 'alert.json', 'cache.json', 'lock'))
UNITS = '/etc/systemd/system'
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36')

DEFAULTS = {'lang': 'en', 'tz': 'UTC', 'report_times': ['09:00', '15:00', '21:00'],
            'scan_minutes': 15, 'watch_units': [], 'watch_ports': [], 'tls_hosts': [],
            'thresholds': {'mem': 90, 'disk': 85, 'cpu': 90, 'load': 3.0}}

# ----------------------------------------------------------------- i18n
T = {
 'en': dict(
    footer='💬 For support, or to buy a server / VPN, message @mehrzero',
    b_pulse='💓 Get pulse', b_g='🔎 Google', b_ai='🤖 AI', b_msg='💬 Messengers', b_ir='🇮🇷 Iran',
    b_spd='🚀 Speed', b_sec='🔐 Security', b_pwr='🔌 Power', b_lang='🌐 فارسی',
    title='💓 Server pulse', at='🕒 {t} ({tz})', all_ok='✅ Everything is healthy',
    issues='⚠ {n} item(s) need attention', host='🖥 Server: {h} | IP {ip}',
    watch='🛰 Watched: {v}', watch_ok='✅ all up', watch_none='— (none configured)',
    net='🌐 Internet: {i} loss {loss}% | latency {rtt}ms | DNS {dns}ms',
    up='🔌 Up since {t}{how}, {d}', clean=' (after a clean shutdown)', crash=' (after a sudden power loss)',
    res='📈 CPU {cpu}% | RAM {mem}% | Disk {disk}% | Load {load}',
    traffic='📊 Traffic today {d} | this month {m}', avg_conn=' | avg connect {ms}ms',
    country='🏷 IP country: Google {g} | Cloudflare {c} | ipinfo {i}',
    bl='🚫 Blacklists: {v}', bl_clean='clean',
    bl_pbl='ℹ {v}: policy list for addresses that should not send e-mail; not a spam listing',
    sec_line='🔐 TLS {cert} | failed SSH (24h) {fail} | updates {upd}', days='{n} days', none='—',
    more='Details: use the buttons below 👇',
    cat_google='🔎 Google', cat_ai='🤖 Western AI', cat_cn='🐉 Chinese AI', cat_msg='💬 Messengers',
    cat_ir='🇮🇷 Iran',
    checked='🕒 Checked {t}', st='   Status: {v}', st_ok='reachable', st_down='no connection',
    code='   HTTP {c} | connect {ms}ms | total {tt}ms', conn='   connect {ms}ms', dest='   Final host: {h}',
    legend='✅ reachable  🟡 challenge / blocked  🟠 region limit  ❌ no connection',
    note_open='Reachable means the page answers this IP, not that account features work.',
    note_ir='Checked from this server, not from inside Iran. Some Iranian sites answer from CDNs abroad.',
    note_g='Country Google sees for this IP: {c}',
    r_region='region restricted', r_captcha='Google captcha', r_cf='bot challenge; usually opens in a browser',
    r_block='blocked or limited ({c})', r_http='HTTP {c}', r_dns='DNS failed', r_refused='connection refused',
    r_timeout='timed out', r_tls='TLS error', r_cert='invalid certificate', r_err='error {c}', r_probe='check failed',
    sec_t='🔐 Security & maintenance', sec_cert='{i} TLS {h}: {n} days left', sec_nocert='ℹ No TLS certificate configured',
    sec_acc='🔑 Successful SSH logins (24h): {n}{ips}', sec_from=' from {v}',
    sec_fail='🚪 Failed SSH attempts (24h): {n}', sec_upd='{i} Pending updates: {n} (security: {s})',
    pwr_t='🔌 Power history', pwr_on='▶ Started: {t}', pwr_gap='   Down for {d} before — {k}',
    pwr_clean='clean shutdown', pwr_crash='sudden stop (power, crash or host)', pwr_none='No history available',
    spd_t='🚀 Approximate server speed', spd_dl='⬇ Download: {v}', spd_ul='⬆ Upload: {v}',
    spd_ping='📶 Latency: {rtt}ms | loss {loss}%', spd_fail='failed',
    spd_note='From this server to Cloudflare; about 70 MB used.',
    wait='⏳ Checking… (about 30 seconds)', wait_spd='⏳ Speed test… (about 30 seconds)',
    alert_t='🔔 Pulse: status changed', alert_note='(each change confirmed by two scans in a row)',
    down_t='🚨 Pulse: watched item down', back_t='✅ Pulse: everything is back up',
    boot_t='🔄 Pulse: server started', boot_gap='Down for {d} before — {k}',
    ready='💓 Pulsegram is active. Use the buttons below 👇', lang_set='🌐 Language: English',
    dur_d='{d} d {h} h', dur_h='{h} h {m} min', dur_m='{m} min', dur_s='{s} s',
    w_res='📈 Server resources', w_net='🌐 Server internet', w_sec='🔐 Security', w_bl='🚫 Blacklists',
    i_internet='Internet', i_unit='service {u}', i_port='port {p}'),
 'fa': dict(
    footer='💬 برای پشتیبانی و خرید سرور و VPN پیام بدهید: @mehrzero',
    b_pulse='💓 گرفتن نبض', b_g='🔎 گوگل', b_ai='🤖 هوش مصنوعی', b_msg='💬 پیام‌رسان‌ها', b_ir='🇮🇷 ایران',
    b_spd='🚀 سرعت', b_sec='🔐 امنیت', b_pwr='🔌 خاموش و روشن', b_lang='🌐 English',
    title='💓 نبض سرور', at='🕒 {t} ({tz})', all_ok='✅ همه‌چیز سالم است',
    issues='⚠ {n} مورد نیاز به توجه دارد', host='🖥 سرور: {h} | آی‌پی {ip}',
    watch='🛰 موارد تحت نظر: {v}', watch_ok='✅ همه سالم', watch_none='— (تنظیم نشده)',
    net='🌐 اینترنت: {i} افت {loss}٪ | تأخیر {rtt}ms | DNS {dns}ms',
    up='🔌 روشن از {t}{how}، {d}', clean=' (پس از خاموشی عادی)', crash=' (پس از قطع ناگهانی)',
    res='📈 پردازنده {cpu}٪ | حافظه {mem}٪ | دیسک {disk}٪ | بار {load}',
    traffic='📊 ترافیک امروز {d} | این ماه {m}', avg_conn=' | میانگین اتصال {ms}ms',
    country='🏷 کشور آی‌پی: گوگل {g} | کلودفلر {c} | ipinfo {i}',
    bl='🚫 لیست سیاه: {v}', bl_clean='پاک',
    bl_pbl='ℹ {v}: فهرست سیاستی برای آی‌پی‌هایی که نباید ایمیل بفرستند؛ اسپم نیست',
    sec_line='🔐 گواهی {cert} | ورود ناموفق SSH (۲۴ ساعت) {fail} | به‌روزرسانی {upd}', days='{n} روز', none='—',
    more='جزئیات با دکمه‌های پایین 👇',
    cat_google='🔎 گوگل', cat_ai='🤖 هوش مصنوعی غربی', cat_cn='🐉 هوش مصنوعی چینی', cat_msg='💬 پیام‌رسان‌ها',
    cat_ir='🇮🇷 ایران',
    checked='🕒 بررسی {t}', st='   وضعیت: {v}', st_ok='باز می‌شود', st_down='بدون اتصال',
    code='   کد پاسخ: {c} | اتصال {ms}ms | کل {tt}ms', conn='   اتصال {ms}ms', dest='   مقصد نهایی: {h}',
    legend='✅ باز می‌شود  🟡 چالش یا مسدودی  🟠 محدودیت منطقه  ❌ بدون اتصال',
    note_open='باز شدن صفحه به معنای کارکردن قابلیت‌های حساب نیست.',
    note_ir='این بررسی از خود سرور است، نه از داخل ایران. بعضی سایت‌های ایرانی از CDN خارج جواب می‌دهند.',
    note_g='کشوری که گوگل برای این آی‌پی می‌بیند: {c}',
    r_region='محدودیت منطقه', r_captcha='کپچای گوگل', r_cf='چالش ضدربات؛ در مرورگر معمولاً باز است',
    r_block='مسدود یا محدود ({c})', r_http='پاسخ {c}', r_dns='DNS ناموفق', r_refused='اتصال رد شد',
    r_timeout='مهلت تمام شد', r_tls='خطای TLS', r_cert='گواهی نامعتبر', r_err='خطای {c}', r_probe='خطای بررسی',
    sec_t='🔐 امنیت و نگهداری', sec_cert='{i} گواهی {h}: {n} روز تا انقضا', sec_nocert='ℹ گواهی TLS تنظیم نشده',
    sec_acc='🔑 ورود موفق SSH در ۲۴ ساعت: {n}{ips}', sec_from=' از {v}',
    sec_fail='🚪 تلاش ناموفق SSH در ۲۴ ساعت: {n}', sec_upd='{i} به‌روزرسانی معوق: {n} (امنیتی: {s})',
    pwr_t='🔌 تاریخچهٔ خاموش و روشن شدن', pwr_on='▶ روشن شد: {t}', pwr_gap='   قبلش {d} خاموش بود — {k}',
    pwr_clean='خاموشی عادی', pwr_crash='قطع ناگهانی (برق، کرش یا میزبان)', pwr_none='تاریخچه‌ای در دسترس نیست',
    spd_t='🚀 سرعت تقریبی اینترنت سرور', spd_dl='⬇ دانلود: {v}', spd_ul='⬆ آپلود: {v}',
    spd_ping='📶 تأخیر: {rtt}ms | افت {loss}٪', spd_fail='ناموفق',
    spd_note='از خود سرور تا Cloudflare؛ حدود ۷۰ مگابایت مصرف شد.',
    wait='⏳ در حال بررسی… (حدود ۳۰ ثانیه)', wait_spd='⏳ آزمون سرعت… (حدود ۳۰ ثانیه)',
    alert_t='🔔 نبض: تغییر وضعیت', alert_note='(هر تغییر در دو بررسی پشت‌سرهم تأیید شده)',
    down_t='🚨 نبض: مورد تحت نظر از کار افتاد', back_t='✅ نبض: همه‌چیز دوباره سالم شد',
    boot_t='🔄 نبض: سرور روشن شد', boot_gap='قبلش {d} خاموش بود — {k}',
    ready='💓 پالس‌گرام فعال شد. از دکمه‌های پایین استفاده کنید 👇', lang_set='🌐 زبان: فارسی',
    dur_d='{d} روز و {h} ساعت', dur_h='{h} ساعت و {m} دقیقه', dur_m='{m} دقیقه', dur_s='{s} ثانیه',
    w_res='📈 منابع سرور', w_net='🌐 اینترنت سرور', w_sec='🔐 امنیت', w_bl='🚫 لیست سیاه',
    i_internet='اینترنت', i_unit='سرویس {u}', i_port='پورت {p}'),
}

# ----------------------------------------------------------------- services
# kind: ai = page + region/captcha detection, web = page, api = 4xx auth answer is fine, tcp = port only
SV = {
 'google': [('Google Search', 'https://www.google.com/search?q=test', 'ai'),
            ('Gmail', 'https://mail.google.com/', 'web'),
            ('Google Accounts', 'https://accounts.google.com/', 'web'),
            ('YouTube', 'https://www.youtube.com/', 'web'),
            ('Gemini', 'https://gemini.google.com/app', 'ai'),
            ('AI Studio', 'https://aistudio.google.com/', 'ai'),
            ('NotebookLM', 'https://notebooklm.google.com/', 'ai'),
            ('Vertex AI', 'https://console.cloud.google.com/vertex-ai', 'web'),
            ('Gemini API', 'https://generativelanguage.googleapis.com/', 'api')],
 'ai': [('ChatGPT', 'https://chatgpt.com/', 'ai'),
        ('OpenAI API', 'https://api.openai.com/v1/models', 'api'),
        ('Claude', 'https://claude.ai/', 'ai'),
        ('Claude API', 'https://api.anthropic.com/v1/models', 'api'),
        ('Copilot', 'https://copilot.microsoft.com/', 'ai'),
        ('Perplexity', 'https://www.perplexity.ai/', 'ai'),
        ('Grok', 'https://grok.com/', 'ai'),
        ('Mistral', 'https://chat.mistral.ai/', 'ai'),
        ('Meta AI', 'https://www.meta.ai/', 'ai')],
 'cn': [('DeepSeek', 'https://chat.deepseek.com/', 'ai'),
        ('DeepSeek API', 'https://api.deepseek.com/', 'api'),
        ('Qwen', 'https://chat.qwen.ai/', 'ai'),
        ('Tongyi', 'https://tongyi.aliyun.com/', 'ai'),
        ('Kimi', 'https://www.kimi.com/', 'ai'),
        ('Doubao', 'https://www.doubao.com/', 'ai'),
        ('Zhipu GLM', 'https://chatglm.cn/', 'ai'),
        ('ERNIE', 'https://yiyan.baidu.com/', 'ai'),
        ('MiniMax', 'https://www.minimax.io/', 'ai'),
        ('Hailuo', 'https://hailuoai.com/', 'ai')],
 'msg': [('Telegram', 'https://web.telegram.org/', 'web'),
         ('Telegram API', 'https://api.telegram.org/', 'api'),
         ('WhatsApp', 'https://web.whatsapp.com/', 'api'),
         ('Signal', 'tcp://chat.signal.org:443', 'tcp'),
         ('Discord', 'https://discord.com/', 'web'),
         ('Viber', 'https://www.viber.com/', 'web'),
         ('WeChat', 'https://web.wechat.com/', 'web'),
         ('VK', 'https://vk.com/', 'web'),
         ('Max', 'https://web.max.ru/', 'web'),
         ('Bale', 'https://web.bale.ai/', 'web'),
         ('Eitaa', 'https://web.eitaa.com/', 'web'),
         ('Rubika', 'https://web.rubika.ir/', 'web'),
         ('Soroush Plus', 'https://web.splus.ir/', 'web')],
 'ir': [('MCI (Hamrah-e Aval)', 'https://mci.ir/', 'web'),
        ('Irancell', 'https://irancell.ir/', 'web'),
        ('Digikala', 'https://www.digikala.com/', 'web'),
        ('Aparat', 'https://www.aparat.com/', 'web'),
        ('Divar', 'https://divar.ir/', 'web'),
        ('Snapp', 'https://snapp.ir/', 'web')]}
IC = {'ok': '✅', 'warn': '🟡', 'limit': '🟠', 'down': '❌'}
REGION = re.compile(r"not available in your (country|region|location)|unsupported_country|"
                    r"isn.t (currently )?(available|supported) in your|not supported in your (country|region)|"
                    r"unavailable in your (country|region)")
CURLERR = {'6': 'r_dns', '7': 'r_refused', '28': 'r_timeout', '35': 'r_tls', '60': 'r_cert'}


# ----------------------------------------------------------------- helpers
def jload(p, d=None):
    try:
        with open(p) as f: return json.load(f)
    except Exception: return d
def jsave(p, o, mode=0o644):
    tmp = p + '.tmp'
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
    with os.fdopen(fd, 'w') as f: json.dump(o, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)
def cfg():
    c = jload(CONF)
    if not c: return None
    for k, v in DEFAULTS.items(): c.setdefault(k, v)
    return c
def L(_key, **kw):
    c = cfg() or {}
    return T.get(c.get('lang', 'en'), T['en'])[_key].format(**kw)
def tz():
    name = (cfg() or {}).get('tz', 'UTC')
    try: return zoneinfo.ZoneInfo(name) if zoneinfo else datetime.timezone.utc
    except Exception: return datetime.timezone.utc
def fmt_t(ts): return datetime.datetime.fromtimestamp(ts, tz()).strftime('%Y-%m-%d %H:%M')
def dur(s):
    s = int(s); d, h, m = s // 86400, s % 86400 // 3600, s % 3600 // 60
    if s < 60: return L('dur_s', s=s)
    return L('dur_d', d=d, h=h) if d else (L('dur_h', h=h, m=m) if h else L('dur_m', m=m))
def gb(b): return L('none') if b is None else (f'{b / 1024**3:.2f}GB' if b >= 1024**3 else f'{b / 1024**2:.0f}MB')
def sh(*a, t=30):
    try: return subprocess.run(a, capture_output=True, text=True, timeout=t).stdout
    except Exception: return ''
def tty_input(prompt):
    """read from the terminal even when the installer is piped from curl"""
    try:
        with open('/dev/tty') as tty:
            print(prompt, end='', flush=True); return tty.readline().strip()
    except OSError:
        return input(prompt).strip()


# ----------------------------------------------------------------- telegram
def keyboard():
    k = lambda n: {'text': L(n)}
    return json.dumps({'keyboard': [[k('b_pulse')], [k('b_g'), k('b_ai')], [k('b_msg'), k('b_ir')],
                                    [k('b_spd'), k('b_sec'), k('b_pwr')], [k('b_lang')]],
                       'resize_keyboard': True, 'is_persistent': True})
def call(tok, m, **k):
    try:
        with urllib.request.urlopen(f'https://api.telegram.org/bot{tok}/{m}',
                                    urllib.parse.urlencode(k).encode(), timeout=40) as r:
            return json.load(r)
    except urllib.error.HTTPError as e: raise SystemExit(f'Telegram error {e.code}') from None
    except Exception as e: raise SystemExit('Telegram connection failed: ' + type(e).__name__) from None
def send(text):
    c = cfg()
    if not c or not c.get('token'): sys.exit('Pulsegram is not set up. Run: pulsegram setup')
    text = text[:3900] + '\n\n' + L('footer')
    for n in range(3):
        try: call(c['token'], 'sendMessage', chat_id=c['chat'], text=text, reply_markup=keyboard()); return
        except SystemExit:
            if n == 2: raise
            time.sleep(10)


# ----------------------------------------------------------------- watched items (fast, every 3 min)
def tcp(p, h='127.0.0.1', t=5):
    try: socket.create_connection((h, p), t).close(); return True
    except OSError: return False
def watched():
    c = cfg() or DEFAULTS
    out = {L('i_internet'): tcp(443, '1.1.1.1', 8) or tcp(443, '8.8.8.8', 8)}
    for u in c['watch_units']:
        out[L('i_unit', u=u)] = subprocess.run(['systemctl', 'is-active', '-q', u]).returncode == 0
    udp = sh('ss', '-Hlnu')
    for p in c['watch_ports']:
        num, _, proto = str(p).partition('/')
        ok = (f':{num} ' in udp) if proto == 'udp' else tcp(int(num))
        out[L('i_port', p=p)] = ok
    return out


# ----------------------------------------------------------------- service probe
def probe(item):
    name, url, kind = item
    if kind == 'tcp':
        h, p = url[6:].rsplit(':', 1); t0 = time.time(); ok = tcp(int(p), h, 8)
        return name, dict(s='ok' if ok else 'down', ms=int((time.time() - t0) * 1000) if ok else 0,
                          r='' if ok else 'st_down', a={})
    try:
        r = subprocess.run(['curl', '-s', '-L', '--max-redirs', '5', '-m', '15', '--compressed', '-A', UA,
                            '-H', 'Accept-Language: en-US,en;q=0.9', '-D', '/dev/stderr', '-o', '-', '-w',
                            '\n@@PG@@%{http_code}|%{time_connect}|%{exitcode}|%{time_total}|%{url_effective}', url],
                           capture_output=True, timeout=25)
        body, _, w = r.stdout.decode('utf-8', 'ignore').rpartition('\n@@PG@@')
        code, tc, ex, tt, eff = w.split('|', 4); code = int(code); ms = int(float(tc) * 1000)
    except Exception:
        return name, dict(s='down', ms=0, r='r_probe', a={})
    X = dict(code=code, tt=int(float(tt) * 1000), host=urllib.parse.urlsplit(eff).hostname or '', ms=ms, a={})
    hdr = r.stderr.decode('utf-8', 'ignore').lower(); low = body[:400000].lower()
    if code == 0:
        return name, dict(X, s='down', ms=0, r=CURLERR.get(ex, 'r_err'), a={'c': ex}, code=0)
    if kind == 'ai' and REGION.search(low): return name, dict(X, s='limit', r='r_region')
    if '/sorry/' in eff or 'unusual traffic' in low: return name, dict(X, s='warn', r='r_captcha')
    if 'cf-mitigated: challenge' in hdr or 'just a moment' in low[:20000]: return name, dict(X, s='warn', r='r_cf')
    if code < 400 or (kind == 'api' and code in (400, 401, 404, 405)): return name, dict(X, s='ok', r='')
    if code in (403, 429, 451): return name, dict(X, s='warn', r='r_block', a={'c': code})
    return name, dict(X, s='warn', r='r_http', a={'c': code})
def reason(v): return L(v['r'], **v.get('a', {})) if v.get('r') else ''


# ----------------------------------------------------------------- system info
def ping(h):
    o = sh('ping', '-c', '5', '-i', '0.3', '-W', '2', '-q', h, t=20)
    loss = re.search(r'([\d.]+)% packet loss', o); avg = re.search(r'= [\d.]+/([\d.]+)/', o)
    return (float(loss.group(1)) if loss else 100.0), (float(avg.group(1)) if avg else None)
def internet():
    res = [ping(h) for h in ('1.1.1.1', '8.8.8.8')]
    t0 = time.time()
    try: socket.getaddrinfo('www.google.com', 443); dns = int((time.time() - t0) * 1000)
    except OSError: dns = None
    loss = min(v[0] for v in res); rtts = [v[1] for v in res if v[1]]
    avg = round(sum(rtts) / len(rtts), 1) if rtts else None
    s = 'down' if loss >= 50 or dns is None else ('warn' if loss > 0 or (avg or 0) > 150 or dns > 1000 else 'ok')
    return dict(s=s, loss=loss, rtt=avg, dns=dns)
def resources():
    def rd():
        v = list(map(int, open('/proc/stat').readline().split()[1:])); return v[3] + v[4], sum(v)
    i1, t1 = rd(); time.sleep(0.5); i2, t2 = rd()
    cpu = round(100 * (1 - (i2 - i1) / max(t2 - t1, 1)))
    m = {l.split(':')[0]: int(l.split()[1]) for l in open('/proc/meminfo')}; st = os.statvfs('/')
    mem = 100 - 100 * m['MemAvailable'] // m['MemTotal']; disk = 100 - 100 * st.f_bavail // st.f_blocks
    load = float(open('/proc/loadavg').read().split()[0])
    today = month = None
    f = sh('vnstat', '--oneline', 'b').strip().split(';')
    if len(f) > 10 and f[0] == '1':
        try: today, month = int(f[5]), int(f[10])
        except ValueError: pass
    th = (cfg() or DEFAULTS)['thresholds']
    s = 'warn' if mem >= th['mem'] or disk >= th['disk'] or load >= th['load'] or cpu >= th['cpu'] else 'ok'
    return dict(s=s, cpu=cpu, mem=mem, disk=disk, load=load, today=today, month=month)
def boots():
    try: bl = json.loads(sh('journalctl', '--list-boots', '-o', 'json', '--no-pager') or '[]')
    except Exception: bl = []
    bl = sorted(bl, key=lambda b: b.get('first_entry', 0)); out = []
    for i, b in enumerate(bl):
        e = dict(start=b['first_entry'] / 1e6, gap=None, clean=None)
        if i:
            p = bl[i - 1]; e['gap'] = e['start'] - p['last_entry'] / 1e6
            tail = sh('journalctl', '-b', p['boot_id'], '-o', 'cat', '-n', '400', '--no-pager')
            e['clean'] = bool(re.search(r'Reached target .*(Shutdown|Power-Off|Reboot)|'
                                        r'System is (rebooting|powering off)|shutdown\.target', tail))
        out.append(e)
    return out[::-1][:8]
def cert_days(path=None, host=None):
    if host:
        o = sh('sh', '-c', f'echo | timeout 10 openssl s_client -connect {host}:443 -servername {host} 2>/dev/null'
                           ' | openssl x509 -noout -enddate')
    else:
        o = sh('openssl', 'x509', '-in', path, '-noout', '-enddate')
    if '=' not in o: return None
    try:
        end = datetime.datetime.strptime(o.split('=', 1)[1].strip(), '%b %d %H:%M:%S %Y %Z')
        return int((end.replace(tzinfo=datetime.timezone.utc).timestamp() - time.time()) // 86400)
    except ValueError: return None
def security():
    c = cfg() or DEFAULTS; certs = {}
    for h in c['tls_hosts']: certs[h] = cert_days(host=h)
    for p in glob.glob('/etc/letsencrypt/live/*/cert.pem'):
        certs.setdefault(p.split('/')[-2], cert_days(path=p))
    log = sh('journalctl', '-u', 'ssh', '-u', 'sshd', '--since', '-24h', '-o', 'cat', '--no-pager')
    acc = re.findall(r'Accepted \S+ for \S+ from (\S+)', log)
    fail = len(re.findall(r'Failed password|Invalid user|authentication failure', log))
    if shutil.which('apt'):
        up = [l for l in sh('apt', 'list', '--upgradable').splitlines() if '/' in l]
        sec = sum('security' in l for l in up)
    elif shutil.which('dnf'):
        up = [l for l in sh('dnf', '-q', 'check-update').splitlines() if l.strip()]
        sec = len([l for l in sh('dnf', '-q', 'updateinfo', 'list', '--security').splitlines() if l.strip()])
    else: up, sec = [], 0
    bad = [d for d in certs.values() if d is not None and d < 14]
    s = 'down' if any(d < 0 for d in bad) else ('warn' if bad or sec else 'ok')
    return dict(s=s, certs=certs, acc=len(acc), acc_ip=sorted(set(acc))[:3], fail=fail, upd=len(up), sec=sec)
def ipinfo():
    res = {}
    o = sh('curl', '-s', '-m', '12', '-A', UA, '-H', 'Cookie: SOCS=CAI', 'https://www.youtube.com/')
    m = re.search(r'"GL":"([A-Z]{2})"', o); res['google'] = m.group(1) if m else '?'
    tr = sh('curl', '-s', '-m', '10', 'https://www.cloudflare.com/cdn-cgi/trace')
    m = re.search(r'loc=([A-Z]{2})', tr); res['cloudflare'] = m.group(1) if m else '?'
    m = re.search(r'ip=([\d.]+)', tr); ip = m.group(1) if m else None; res['ip'] = ip or '?'
    m = re.search(r'"country":\s*"([A-Z]{2})"', sh('curl', '-s', '-m', '10', 'https://ipinfo.io/json'))
    res['ipinfo'] = m.group(1) if m else '?'
    listed, unknown, policy = [], [], []
    if ip:
        rev = '.'.join(ip.split('.')[::-1])
        for bl in ('zen.spamhaus.org', 'b.barracudacentral.org', 'bl.spamcop.net', 'psbl.surriel.com',
                   'dnsbl-1.uceprotect.net'):
            try:
                a = socket.gethostbyname(f'{rev}.{bl}')
                if a.startswith('127.255.255.'): unknown.append(bl)            # resolver refused
                elif bl == 'zen.spamhaus.org' and a in ('127.0.0.10', '127.0.0.11'): policy.append('Spamhaus PBL')
                else: listed.append(bl)
            except OSError: pass
    res.update(listed=listed, unknown=unknown, policy=policy, s='warn' if listed else 'ok')
    return res


# ----------------------------------------------------------------- scan
def scan():
    os.makedirs(VAR, mode=0o700, exist_ok=True)
    with open(LOCK, 'w') as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        old = jload(SCAN)
        if old and time.time() - old['ts'] < 45: return old
        res = resources()                       # before probes, so curl load does not skew CPU
        items = [(c, it) for c, l in SV.items() for it in l]
        with ThreadPoolExecutor(8) as ex:
            futs = {ex.submit(probe, it): c for c, it in items}
            f_net, f_sec, f_ip, f_boot = (ex.submit(f) for f in (internet, security, ipinfo, boots))
            svcs = {c: {} for c in SV}
            for f, c in futs.items():
                n, v = f.result(); svcs[c][n] = v
        r = dict(ts=time.time(), watch=watched(), svc=svcs, net=f_net.result(), res=res,
                 sec=f_sec.result(), ip=f_ip.result(), boots=f_boot.result())
        jsave(SCAN, r)
        return r
def fresh(max_age=1200):
    r = jload(SCAN)
    return r if r and time.time() - r['ts'] < max_age else scan()


# ----------------------------------------------------------------- messages
def counts(d):
    c = {k: 0 for k in IC}
    for v in d.values(): c[v['s']] += 1
    return ' '.join(f'{IC[k]}{n}' for k, n in c.items() if n)
def summary(r, title=None):
    w = r['watch']; bad_w = [k for k, v in w.items() if not v]
    issues = len(bad_w) + sum(v['s'] != 'ok' for d in r['svc'].values() for v in d.values()) + \
        sum(r[k]['s'] != 'ok' for k in ('net', 'res', 'sec', 'ip'))
    n, rs, sc, ip = r['net'], r['res'], r['sec'], r['ip']
    up = time.time() - float(open('/proc/uptime').read().split()[0])
    b = r['boots'][0] if r['boots'] else {}
    how = '' if b.get('clean') is None else (L('clean') if b['clean'] else L('crash'))
    cd = [d for d in sc['certs'].values() if d is not None]
    out = [title or L('title'), L('at', t=fmt_t(r['ts']), tz=(cfg() or DEFAULTS)['tz']),
           L('host', h=socket.gethostname(), ip=ip['ip']), '',
           L('all_ok') if not issues else L('issues', n=issues), '',
           L('watch', v=(L('watch_ok') if not bad_w else '❌ ' + ', '.join(bad_w))),
           L('net', i=IC[n['s']], loss=f"{n['loss']:g}", rtt=n['rtt'], dns=n['dns']),
           L('up', t=fmt_t(up), how=how, d=dur(time.time() - up)),
           L('res', cpu=rs['cpu'], mem=rs['mem'], disk=rs['disk'], load=rs['load']),
           L('traffic', d=gb(rs['today']), m=gb(rs['month'])), '']
    for c, d in r['svc'].items():
        ms = [v['ms'] for v in d.values() if v['ms']]
        extra = L('avg_conn', ms=sum(ms) // len(ms)) if c == 'ir' and ms else ''
        out.append(f"{L('cat_' + c)}: {counts(d)}{extra}")
        out += [f"  {IC[v['s']]} {k}" + (f' — {reason(v)}' if v.get('r') else '') for k, v in d.items()]
        out.append('')
    out += [L('country', g=ip['google'], c=ip['cloudflare'], i=ip['ipinfo']),
            L('bl', v=L('bl_clean') if not ip['listed'] else ', '.join(ip['listed'])),
            L('sec_line', cert=L('days', n=min(cd)) if cd else L('none'), fail=sc['fail'], upd=sc['upd']),
            '', L('more')]
    return '\n'.join(out)
def detail(r, cats):
    out = [L('checked', t=fmt_t(r['ts'])), '']
    for c in cats:
        out.append(L('cat_' + c))
        for k, v in r['svc'][c].items():
            out.append(f"{IC[v['s']]} {k}")
            out.append(L('st', v=reason(v) or (L('st_ok') if v['s'] == 'ok' else L('st_down'))))
            if v.get('code'): out.append(L('code', c=v['code'], ms=v['ms'], tt=v['tt']))
            elif v['ms']: out.append(L('conn', ms=v['ms']))
            if v.get('host'): out.append(L('dest', h=v['host']))
        out.append('')
    out += [L('legend'), L('note_open')]
    if 'ir' in cats: out.append(L('note_ir'))
    if 'google' in cats: out.append(L('note_g', c=r['ip']['google']))
    return '\n'.join(out)
def sec_msg(r):
    s, ip = r['sec'], r['ip']; out = [L('sec_t'), '']
    for h, d in s['certs'].items():
        out.append(L('sec_cert', i=IC['ok'] if d is not None and d >= 14 else IC['warn'], h=h, n=d))
    if not s['certs']: out.append(L('sec_nocert'))
    out += [L('sec_acc', n=s['acc'], ips=L('sec_from', v=', '.join(s['acc_ip'])) if s['acc_ip'] else ''),
            L('sec_fail', n=s['fail']),
            L('sec_upd', i=IC['warn'] if s['sec'] else IC['ok'], n=s['upd'], s=s['sec']),
            f"{IC[ip['s']]} " + L('bl', v=L('bl_clean') if not ip['listed'] else ', '.join(ip['listed'])),
            *([L('bl_pbl', v=', '.join(ip['policy']))] if ip.get('policy') else []),
            L('country', g=ip['google'], c=ip['cloudflare'], i=ip['ipinfo'])]
    return '\n'.join(out)
def power_msg(r):
    out = [L('pwr_t'), '']
    for b in r['boots']:
        out.append(L('pwr_on', t=fmt_t(b['start'])))
        if b['gap'] is not None:
            out.append(L('pwr_gap', d=dur(b['gap']), k=L('pwr_clean') if b['clean'] else L('pwr_crash')))
    if not r['boots']: out.append(L('pwr_none'))
    return '\n'.join(out)
def speed():
    url = 'https://speed.cloudflare.com/'
    dl = sh('curl', '-s', '-o', '/dev/null', '-m', '40', '-w', '%{speed_download}', url + '__down?bytes=50000000', t=50)
    try:
        ul = subprocess.run(['curl', '-s', '-o', '/dev/null', '-m', '40', '-w', '%{speed_upload}', '--data-binary',
                             '@-', url + '__up'], input=b'\0' * 20_000_000, capture_output=True, timeout=50).stdout.decode()
    except Exception: ul = ''
    n = internet()
    def mb(v):
        try: return f'{float(v) * 8 / 1e6:.0f} Mbps' if float(v) > 0 else L('spd_fail')
        except ValueError: return L('spd_fail')
    return '\n'.join([L('spd_t'), '', L('spd_dl', v=mb(dl)), L('spd_ul', v=mb(ul)),
                      L('spd_ping', rtt=n['rtt'], loss=f"{n['loss']:g}"), '', L('spd_note')])


# ----------------------------------------------------------------- alerts
def flat(r):
    m = {}
    for c, d in r['svc'].items():
        for n, v in d.items(): m[f"{L('cat_' + c)} | {n}"] = v['s']
    for k, t in (('net', 'w_net'), ('res', 'w_res'), ('sec', 'w_sec'), ('ip', 'w_bl')): m[L(t)] = r[k]['s']
    return m
def alerts(r):
    st = jload(ALERT, {}); cur = flat(r)
    if 'c' not in st or st.get('lang') != cfg()['lang']:
        jsave(ALERT, {'c': cur, 'p': {}, 'lang': cfg()['lang']}); return
    c, p, ch = st['c'], st.get('p', {}), []
    for k, v in cur.items():
        if c.get(k) == v: p.pop(k, None)
        elif p.get(k) == v: ch.append((k, c.get(k), v)); c[k] = v; p.pop(k)
        else: p[k] = v
    for k in [k for k in c if k not in cur]: c.pop(k)
    jsave(ALERT, {'c': c, 'p': p, 'lang': st['lang']})
    if ch:
        send(L('alert_t') + '\n\n' + '\n'.join(f"{IC.get(o, '—')} → {IC[n]} {k}" for k, o, n in ch) +
             '\n\n' + L('alert_note'))
def watch():
    if not cfg(): return
    bad = sorted(k for k, v in watched().items() if not v)
    if bad: time.sleep(20); bad = sorted(k for k, v in watched().items() if not v)
    old = jload(STATE, [])
    if bad != old:
        send(L('down_t') + '\n\n' + '\n'.join('❌ ' + b for b in bad) if bad else L('back_t'))
        jsave(STATE, bad)


# ----------------------------------------------------------------- telegram listener
def listen():
    off, last = None, {}
    while True:
        c = cfg()
        if not c or not c.get('token'): time.sleep(30); continue
        try:
            if off is None:
                r = call(c['token'], 'getUpdates', offset=-1, timeout=0)['result']
                off = r[-1]['update_id'] + 1 if r else 0
            for u in call(c['token'], 'getUpdates', timeout=25, offset=off, allowed_updates='["message"]')['result']:
                off = u['update_id'] + 1; m = u.get('message') or {}
                if str(m.get('chat', {}).get('id')) != str(c['chat']) or str(m.get('from', {}).get('id')) != str(c['chat']):
                    continue
                t = m.get('text', '')
                # buttons are matched in both languages
                key = next((k for lg in T.values() for k in ('b_pulse', 'b_g', 'b_ai', 'b_msg', 'b_ir', 'b_spd',
                            'b_sec', 'b_pwr', 'b_lang') if lg[k] == t), None)
                if t in ('/start', '/pulse', '/nabz'): key = 'b_pulse'
                if not key or time.time() - last.get(key, 0) < (60 if key == 'b_spd' else 3): continue
                last[key] = time.time()
                if key == 'b_pulse': send(L('wait')); send(summary(scan()))
                elif key == 'b_g': send(detail(fresh(), ['google']))
                elif key == 'b_ai': send(detail(fresh(), ['ai', 'cn']))
                elif key == 'b_msg': send(detail(fresh(), ['msg']))
                elif key == 'b_ir': send(detail(fresh(), ['ir']))
                elif key == 'b_sec': send(sec_msg(fresh()))
                elif key == 'b_pwr': send(power_msg(fresh()))
                elif key == 'b_spd': send(L('wait_spd')); send(speed())
                elif key == 'b_lang': set_lang('en' if c['lang'] == 'fa' else 'fa'); send(L('lang_set'))
        except SystemExit as e: print(str(e)[:80], flush=True); time.sleep(10)
        except Exception as e: print(type(e).__name__, flush=True); time.sleep(10)


# ----------------------------------------------------------------- setup / systemd
def need_root():
    if os.geteuid() != 0: sys.exit('Please run as root (sudo).')
def set_lang(lang):
    c = cfg(); c['lang'] = lang; jsave(CONF, c, 0o600)
def setup():
    need_root(); os.makedirs(ETC, mode=0o700, exist_ok=True)
    c = cfg() or dict(DEFAULTS)
    env = os.environ
    lang = env.get('PULSEGRAM_LANG') or tty_input('Language / زبان [en/fa] (en): ').lower() or 'en'
    c['lang'] = 'fa' if lang.startswith('f') else 'en'
    sys_tz = (sh('timedatectl', 'show', '-p', 'Timezone', '--value').strip() or 'UTC')
    def_tz = 'Asia/Tehran' if c['lang'] == 'fa' else sys_tz
    c['tz'] = env.get('PULSEGRAM_TZ') or tty_input(f'Timezone for reports ({def_tz}): ') or def_tz
    try: zoneinfo and zoneinfo.ZoneInfo(c['tz'])
    except Exception: print(f"Unknown timezone {c['tz']}, using UTC"); c['tz'] = 'UTC'
    if env.get('PULSEGRAM_TOKEN') and env.get('PULSEGRAM_CHAT'):
        c['token'], c['chat'] = env['PULSEGRAM_TOKEN'], int(env['PULSEGRAM_CHAT'])
        jsave(CONF, c, 0o600); send(L('ready')); print('OK'); return
    print('\n1) In Telegram open @BotFather, send /newbot and copy the token.')
    tok = getpass.getpass('2) Paste the bot token (hidden): ').strip()
    me = call(tok, 'getMe')['result']['username']; code = secrets.token_hex(3)
    subprocess.run(['systemctl', 'stop', 'pulsegram-listen'], stderr=subprocess.DEVNULL)
    print(f'3) Open this link and press START (5 minutes):\n   https://t.me/{me}?start={code}\n'
          f'   or send this to the bot:  /start {code}', flush=True)
    off, end = 0, time.time() + 300
    while time.time() < end:
        for u in call(tok, 'getUpdates', timeout=20, offset=off)['result']:
            off = u['update_id'] + 1; m = u.get('message') or {}
            if m.get('text') == f'/start {code}':
                c['token'], c['chat'] = tok, m['chat']['id']; jsave(CONF, c, 0o600)
                call(tok, 'getUpdates', offset=off, timeout=0)
                send(L('ready')); print('\n✅ Connected. Check your Telegram.'); return
    sys.exit('Timed out. Run: pulsegram setup')
def unit(name, body):
    with open(f'{UNITS}/{name}', 'w') as f: f.write(body)
def timers():
    need_root(); c = cfg() or DEFAULTS; exe = os.path.realpath(sys.argv[0])
    svc = lambda d, a, extra='': (f'[Unit]\nDescription=Pulsegram {d}\nAfter=network-online.target\n'
                                  f'Wants=network-online.target\nConditionPathExists={CONF}\n'
                                  f'[Service]\nType=oneshot\nTimeoutStartSec=5min\nExecStart={exe} {a}\n{extra}')
    times = sorted({t.strip() for t in c['report_times'] if re.fullmatch(r'\d{1,2}:\d{2}', t.strip())})
    unit('pulsegram-report.service', svc('report', 'report'))
    unit('pulsegram-report.timer', '[Unit]\nDescription=Pulsegram daily reports\n[Timer]\n' +
         ''.join(f'OnCalendar=*-*-* {t}:00 {c["tz"]}\n' for t in times) +
         'AccuracySec=10s\n[Install]\nWantedBy=timers.target\n')
    unit('pulsegram-scan.service', svc('scan', 'scan'))
    unit('pulsegram-scan.timer', f'[Unit]\nDescription=Pulsegram scan\n[Timer]\nOnBootSec=5min\n'
         f'OnUnitActiveSec={int(c["scan_minutes"])}min\n[Install]\nWantedBy=timers.target\n')
    unit('pulsegram-watch.service', svc('watch', 'watch'))
    unit('pulsegram-watch.timer', '[Unit]\nDescription=Pulsegram watch\n[Timer]\nOnBootSec=3min\n'
         'OnUnitActiveSec=3min\n[Install]\nWantedBy=timers.target\n')
    unit('pulsegram-boot.service', svc('boot', 'boot'))
    unit('pulsegram-boot.timer', '[Unit]\nDescription=Pulsegram boot notice\n[Timer]\nOnBootSec=60s\n'
         '[Install]\nWantedBy=timers.target\n')
    unit('pulsegram-listen.service',
         f'[Unit]\nDescription=Pulsegram Telegram buttons\nAfter=network-online.target\nWants=network-online.target\n'
         f'[Service]\nExecStart={exe} listen\nRestart=always\nRestartSec=10\nMemoryMax=250M\n'
         f'NoNewPrivileges=yes\nProtectSystem=strict\nProtectHome=yes\nPrivateTmp=yes\n'
         f'StateDirectory=pulsegram\nStateDirectoryMode=0700\n'
         f'ReadWritePaths={VAR} {ETC}\n[Install]\nWantedBy=multi-user.target\n')
    os.makedirs(VAR, mode=0o700, exist_ok=True)
    subprocess.run(['systemctl', 'daemon-reload'], check=True)
    subprocess.run(['systemctl', 'enable', '--now', 'pulsegram-report.timer', 'pulsegram-scan.timer',
                    'pulsegram-watch.timer', 'pulsegram-listen.service'], check=True)
    # enable only: starting it now would announce a reboot that did not happen
    subprocess.run(['systemctl', 'enable', 'pulsegram-boot.timer'], check=True)
    subprocess.run(['systemctl', 'restart', 'pulsegram-listen.service'])
    print('timers installed')
def uninstall():
    need_root()
    names = [os.path.basename(p) for p in glob.glob(f'{UNITS}/pulsegram-*')]
    if names: subprocess.run(['systemctl', 'disable', '--now', *names], stderr=subprocess.DEVNULL)
    for p in glob.glob(f'{UNITS}/pulsegram-*'): os.remove(p)
    subprocess.run(['systemctl', 'daemon-reload'])
    shutil.rmtree(ETC, ignore_errors=True); shutil.rmtree(VAR, ignore_errors=True)
    exe = os.path.realpath(sys.argv[0])
    if exe.startswith('/usr/local/bin/'): os.remove(exe)
    print('Pulsegram removed. (vnstat was left installed)')


def main():
    a = sys.argv[1:] or ['help']
    cmd = a[0]
    if cmd in ('scan', 'report', 'boot', 'watch', 'listen', 'status', 'timers', 'lang', 'setup', 'uninstall'):
        need_root()
    if cmd == 'setup': setup()
    elif cmd == 'timers': timers()
    elif cmd == 'status': print(summary(scan()))
    elif cmd == 'report': r = scan(); send(summary(r)); alerts(r)
    elif cmd == 'scan':
        if cfg(): alerts(scan())
    elif cmd == 'boot':
        if cfg():
            r = scan(); b = r['boots'][0] if r['boots'] else {}; t = L('boot_t')
            if b.get('gap') is not None:
                t += '\n' + L('boot_gap', d=dur(b['gap']), k=L('pwr_clean') if b['clean'] else L('pwr_crash'))
            send(summary(r, t))
    elif cmd == 'watch': watch()
    elif cmd == 'listen': listen()
    elif cmd == 'speed': print(speed())
    elif cmd == 'lang' and len(a) > 1 and a[1] in ('fa', 'en'): set_lang(a[1]); print(L('lang_set'))
    elif cmd == 'uninstall': uninstall()
    elif cmd == 'version': print(f'pulsegram {VERSION}  {REPO}')
    else: print(__doc__)


if __name__ == '__main__':
    main()
