import imaplib, re
env = {}
for line in open('/data/home/.hermes/.env', errors='ignore'):
    m = re.match(r'^([A-Z_]+)=(.*)$', line.strip())
    if m: env[m.group(1)] = m.group(2).strip().strip('"').strip("'")
M = imaplib.IMAP4_SSL(env.get('EMAIL_IMAP_HOST','imap.ionos.com'))
M.login(env['EMAIL_ADDRESS'], env['EMAIL_PASSWORD'])
typ, boxes = M.list()
names = [b.decode().split(' "/" ')[-1].strip('"') for b in boxes]
print('folders:', names)
for box in names:
    if 'sent' not in box.lower(): continue
    M.select('"%s"' % box)
    typ, data = M.search(None, 'ALL')
    ids = data[0].split()[-8:]
    for i in ids:
        typ, d = M.fetch(i, '(BODY.PEEK[HEADER.FIELDS (SUBJECT TO DATE)])')
        print(box, '|', d[0][1].decode('utf-8','replace').replace('\r\n',' | ')[:200])
M.logout()
