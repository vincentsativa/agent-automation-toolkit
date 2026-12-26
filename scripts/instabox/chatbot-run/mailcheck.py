import imaplib, email, os, re
env = {}
for line in open('/data/home/.hermes/.env', errors='ignore'):
    m = re.match(r'^([A-Z_]+)=(.*)$', line.strip())
    if m: env[m.group(1)] = m.group(2).strip().strip('"').strip("'")
user, pw = env.get('EMAIL_ADDRESS'), env.get('EMAIL_PASSWORD')
host = env.get('EMAIL_IMAP_HOST', 'imap.ionos.com')
print('login as', user, 'host', host, 'pw set', bool(pw))
M = imaplib.IMAP4_SSL(host)
M.login(user, pw)
for box in ['INBOX']:
    M.select(box)
    typ, data = M.search(None, 'ALL')
    ids = data[0].split()[-6:]
    print(box, 'recent ids', len(ids))
    for i in ids:
        typ, d = M.fetch(i, '(BODY.PEEK[HEADER.FIELDS (SUBJECT DATE FROM TO)])')
        hdr = d[0][1].decode('utf-8', 'replace').replace('\r\n', ' | ')
        print(' -', hdr[:180])
M.logout()
