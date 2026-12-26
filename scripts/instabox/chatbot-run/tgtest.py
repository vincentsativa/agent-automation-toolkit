import re, json, urllib.request, urllib.parse
env = {}
for line in open('/data/home/.hermes/.env', errors='ignore'):
    m = re.match(r'^([A-Z_]+)=(.*)$', line.strip())
    if m: env[m.group(1)] = m.group(2).strip().strip('"').strip("'")
tok = env.get('TELEGRAM_BOT_TOKEN'); chat = env.get('TELEGRAM_HOME_CHANNEL')
print('token set', bool(tok), 'chat', chat)
def call(method, payload):
    url = f'https://api.telegram.org/bot{tok}/{method}'
    data = urllib.parse.urlencode(payload).encode()
    with urllib.request.urlopen(urllib.request.Request(url, data=data), timeout=25) as r:
        return json.load(r)
me = call('getMe', {})
print('getMe ok:', me.get('ok'), me.get('result', {}).get('username'))
r = call('sendMessage', {'chat_id': chat, 'text': 'Panel cron delivery test from the box - this proves the 5-chatbot job can reach Telegram. Nothing else needed.'})
print('sendMessage ok:', r.get('ok'), '| message_id', r.get('result', {}).get('message_id'), '| error', r.get('description'))
