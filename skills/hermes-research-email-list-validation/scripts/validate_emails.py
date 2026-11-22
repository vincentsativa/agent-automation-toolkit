# validate_emails.py
# Syntax + DNS + SMTP(STARTTLS, port 25) email validator with catch-all detection.
# Interpreter: C:\Users\<user>\AppData\Local\Programs\Python\Python311\python.exe (dnspython installed)
# Usage: python validate_emails.py list.txt
# Output: good.txt (250 confirmed), bad.txt (hard 5xx), unknown.txt (catch-all, greylist, timeout)
import sys, re, time, socket, ssl
import dns.resolver

HELO_DOMAIN = 'phantom-byte.com'
MAIL_FROM = 'hello@phantom-byte.com'
TIMEOUT = 20
CATCHALL_PROBE_PREFIX = 'zzqq-never-exists-9931'
DOMAIN_CACHE = {}

def is_syntax_valid(a):
    return re.match(r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$', a) is not None

def get_mx(domain):
    if domain in DOMAIN_CACHE:
        return DOMAIN_CACHE[domain]
    try:
        answers = dns.resolver.resolve(domain, 'MX')
        mx = sorted([(r.preference, str(r.exchange).rstrip('.')) for r in answers])
        DOMAIN_CACHE[domain] = mx
    except Exception:
        DOMAIN_CACHE[domain] = []
    return DOMAIN_CACHE[domain]

def read_reply(f):
    lines = []
    while True:
        l = f.readline()
        if not l:
            break
        lines.append(l.decode(errors='replace'))
        if len(l) >= 4 and l[3:4] == b' ':
            break
    return ''.join(lines)

def smtp_probe(mx, recipient):
    # Raw sockets, not smtplib: smtplib.starttls raises ValueError on this Windows build.
    try:
        s = socket.create_connection((mx, 25), timeout=TIMEOUT)
        f = s.makefile('rb')
        read_reply(f)  # 220 banner
        s.sendall(('EHLO %s\r\n' % HELO_DOMAIN).encode())
        ehlo = read_reply(f)
        if 'STARTTLS' in ehlo:
            s.sendall(b'STARTTLS\r\n')
            read_reply(f)
            ctx = ssl._create_unverified_context()
            s = ctx.wrap_socket(s, server_hostname=mx)
            f = s.makefile('rb')
            s.sendall(('EHLO %s\r\n' % HELO_DOMAIN).encode())
            read_reply(f)
        s.sendall(('MAIL FROM:<%s>\r\n' % MAIL_FROM).encode())
        mail_reply = read_reply(f)
        if not mail_reply.startswith('250'):
            s.sendall(b'QUIT\r\n'); s.close()
            return ('unknown', 'MAILFROM ' + mail_reply.strip()[:80])
        s.sendall(('RCPT TO:<%s>\r\n' % recipient).encode())
        rcpt = read_reply(f).strip()
        s.sendall(b'QUIT\r\n')
        try: s.close()
        except Exception: pass
        code = rcpt[:3]
        if code == '250':
            return ('good', rcpt[:100])
        elif code.startswith('5'):
            return ('bad', rcpt[:100])
        else:
            return ('unknown', rcpt[:100])
    except Exception as e:
        return ('error', repr(e)[:100])

def verify(addr):
    if not is_syntax_valid(addr):
        return ('bad', 'syntax')
    domain = addr.split('@')[1]
    mx = get_mx(domain)
    if not mx:
        return ('bad', 'no MX')
    # catch-all check first: a 250 for nonsense means 250s prove nothing here
    probe_addr = '%s@%s' % (CATCHALL_PROBE_PREFIX, domain)
    catchall = None
    for _, host in mx[:2]:
        r, m = smtp_probe(host, probe_addr)
        if r in ('good', 'bad'):
            catchall = (r == 'good')
            break
    if catchall is None:
        return ('unknown', 'host unreachable/greylisted')
    if catchall:
        return ('unknown', 'catch-all domain')
    for _, host in mx:
        r, m = smtp_probe(host, addr)
        if r in ('good', 'bad'):
            return (r, m)
        time.sleep(2)
    return ('unknown', 'no MX host answered')

def main():
    path = sys.argv[1]
    addrs = [a.strip() for a in open(path, encoding='utf-8') if a.strip()]
    counts = {'good': 0, 'bad': 0, 'unknown': 0}
    out = {k: open(k + '.txt', 'w', encoding='utf-8') for k in counts}
    for a in addrs:
        r, msg = verify(a)
        counts[r] += 1
        out[r].write('%s\t%s\n' % (a, msg))
        print('%s  %s  %s' % (r.upper().ljust(7), a, msg[:70]))
        time.sleep(2)
    for f in out.values():
        f.close()
    print('\nDONE. good=%d bad=%d unknown=%d (good.txt bad.txt unknown.txt)' %
          (counts['good'], counts['bad'], counts['unknown']))

if __name__ == '__main__':
    main()
