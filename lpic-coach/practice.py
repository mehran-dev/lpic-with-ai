"""One practical exercise at a time; free text requires a coach's review."""
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import json
import os
import tempfile

DATA = Path(__file__).with_name('practice-progress.json')

LEGACY_EXERCISES = [
    {
        'id': 'practice-01-permissions',
        'title': 'یک فایل، دو تیم؛ permission را خودت تنظیم کن',
        'context': 'روی یک VM تمرینی Linux با sudo کار کن. هدف: فقط آدم‌های لازم بتوانند deploy.env را بخوانند یا تغییر دهند.',
        'tasks': [
            'groupهای lab_dev و lab_ops و userهای lab_ali، lab_app و lab_opsuser را بساز. lab_ali عضو lab_dev و lab_opsuser عضو lab_ops باشد.',
            'یک deploy.env تمرینی بساز: owner = lab_ali، group = lab_dev. lab_dev بتواند بخواند و بنویسد؛ lab_ops فقط بخواند؛ others هیچ دسترسی نداشته باشند.',
            'حالا owner را به lab_app تغییر بده؛ group و ACL قبلی باید حفظ شوند.',
            'با sudo -u نشان بده lab_ali می‌تواند بنویسد، lab_opsuser می‌تواند بخواند ولی نمی‌تواند بنویسد و nobody نمی‌تواند بخواند.'
        ],
        'tips': [
            {'title': '۱ · ساختن و دیدن user / group',
             'text': 'نام‌ها مخصوص همین lab هستند؛ اگر موجودند اول بررسی کن. -M یعنی بدون home، -U یعنی ساخت group هم‌نام، -s یعنی login shell. -aG عضویت قبلی را حفظ می‌کند. sudo -u یک command را با user دیگر اجرا می‌کند؛ اینجا پسورد یا login برای userهای lab لازم نیست.',
             'code': '''# بررسی قبل از ساخت؛ برای نامِ موجود دوباره useradd/groupadd نزن
getent group lab_dev
getent group lab_ops
getent passwd lab_ali lab_app lab_opsuser
getent passwd nobody

sudo groupadd lab_dev
sudo groupadd lab_ops
sudo useradd -M -U -s /usr/sbin/nologin lab_ali
sudo useradd -M -U -s /usr/sbin/nologin lab_app
sudo useradd -M -U -s /usr/sbin/nologin lab_opsuser
sudo usermod -aG lab_dev lab_ali
sudo usermod -aG lab_ops lab_opsuser

id lab_ali
groups lab_opsuser
getent group lab_dev lab_ops
# همهٔ groupها:
getent group'''},
            {'title': '۲ · ساخت فایل، permission و ACL',
             'text': 'فایل یک group اصلی دارد؛ برای اجازه دادن به group دوم از ACL استفاده کن. همهٔ commandها را در همان shell اجرا کن تا lab_dir باقی بماند. اگر setfacl نصب نیست، در Debian/Ubuntu پکیج acl لازم است: sudo apt install acl.',
             'code': r'''lab_dir=$(mktemp -d /tmp/lpic-permissions.XXXXXX)
chmod 755 "$lab_dir"
printf 'APP_ENV=staging\n' > "$lab_dir/deploy.env"

sudo chown lab_ali:lab_dev "$lab_dir/deploy.env"
sudo chmod 660 "$lab_dir/deploy.env"
sudo setfacl -m g:lab_ops:r-- "$lab_dir/deploy.env"

# فقط owner را عوض کن؛ group دست‌نخورده می‌ماند
sudo chown lab_app "$lab_dir/deploy.env"
ls -l "$lab_dir/deploy.env"
getfacl "$lab_dir/deploy.env"'''},
            {'title': '۳ · اثبات دسترسی؛ نه فقط دیدن ls',
             'text': 'test خروجی متنی ندارد: exit code صفر یعنی مجاز، یک یعنی غیرمجاز. lab_ali بعد از تغییر owner هم از طریق lab_dev دسترسی دارد. ACL mask سقف effective permission برای groupها و named userهاست؛ اینجا باید rw- باشد. اگر نتیجه فرق داشت، همان خروجی را بفرست.',
             'code': '''sudo -u lab_ali sh -c 'printf "ALI_OK\\n" >> "$1"' sh "$lab_dir/deploy.env"
sudo -u lab_opsuser cat "$lab_dir/deploy.env"

sudo -u lab_opsuser test -w "$lab_dir/deploy.env"
echo $?  # انتظار: 1
sudo -u nobody test -r "$lab_dir/deploy.env"
echo $?  # انتظار: 1

stat -c '%U:%G' "$lab_dir/deploy.env"
# انتظار: lab_app:lab_dev
getfacl "$lab_dir/deploy.env"'''},
        ],
        'proof': 'خروجی id، getfacl، owner نهایی و نتیجهٔ تست‌ها را بفرست. اگر گیر کردی، command و error کافی است.',
        'next': 'بعد از تأیید این تمرین: همین owner و permission در Dockerfile یک Next.js app با runtime غیر root.',
        'sources': [
            {'title': 'usermod', 'url': 'https://man7.org/linux/man-pages/man8/usermod.8.html'},
            {'title': 'ACL', 'url': 'https://man7.org/linux/man-pages/man1/setfacl.1.html'},
        ],
    },
    {
        'id': 'practice-02-nonroot',
        'title': 'Next.js را بدون root اجرا کن',
        'context': 'از همان owner و permission استفاده کن؛ این بار داخل یک container. این تمرین برای یک Next.js app قابل build با npm است.',
        'tasks': [
            'در next.config، output: "standalone" را فعال کن و یک Dockerfile با build stage و runtime stage بساز.',
            'فایل‌های runtime را با COPY --chown به user محدود بده و قبل از CMD از USER node استفاده کن.',
            'image را build و container را اجرا کن؛ با id ثابت کن UID صفر نیست و با curl پاسخ app را بررسی کن.'
        ],
        'tips': [
            {'title': 'Dockerfile پایه برای npm و standalone',
             'text': 'فرض: package-lock.json داری. اگر public نداری، یک پوشهٔ خالی public بساز. node در این image از قبل وجود دارد. secret و node_modules محلی را با .dockerignore از build context خارج کن. نوشتن cache در .next به permission درست نیاز دارد.',
             'code': '''FROM node:22-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM node:22-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production
ENV HOSTNAME=0.0.0.0
ENV PORT=3000
COPY --from=builder --chown=node:node /app/.next/standalone ./
COPY --from=builder --chown=node:node /app/.next/static ./.next/static
COPY --from=builder --chown=node:node /app/public ./public
USER node
EXPOSE 3000
CMD ["node", "server.js"]'''},
            {'title': 'بررسی runtime',
             'text': 'تنظیم USER را هم در image و هم در process واقعی بررسی کن. container را با --user root override نکن.',
             'code': '''docker build -t lpic-next-lab .
docker run -d --name lpic-next-lab -p 127.0.0.1:3000:3000 lpic-next-lab
docker inspect --format '{{.Config.User}}' lpic-next-lab
docker exec lpic-next-lab id
curl -I http://127.0.0.1:3000
docker logs --tail 30 lpic-next-lab'''},
        ],
        'proof': 'Dockerfile، خروجی id داخل container و نتیجهٔ curl را بفرست؛ اگر build یا runtime شکست خورد، همان error را بنویس.',
        'next': 'تمرین بعدی را بعد از review خروجی واقعی انتخاب می‌کنیم.',
        'sources': [{'title': 'Next.js Docker example', 'url': 'https://github.com/vercel/next.js/tree/canary/examples/with-docker'}],
    },
]


from curriculum import EXERCISES

ALL_EXERCISES = {e["id"]: e for e in EXERCISES + LEGACY_EXERCISES}
OBJECTIVES = json.loads(Path(__file__).with_name("objectives.json").read_text(encoding="utf-8"))

def read_data():
    if DATA.exists():
        return json.loads(DATA.read_text(encoding='utf-8'))
    return {'version': 1, 'exercises': {}}


def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=path.parent, delete=False) as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write('\n')
        name = handle.name
    os.replace(name, path)


def write_data(data):
    atomic_json(DATA, data)
    for id, record in data['exercises'].items():
        if record.get('report'):
            atomic_json(DATA.parent / 'reports' / f'{id}.json', {
                'exercise_id': id, 'title': record['title'], 'latest': record['report'],
                'attempts': [{'id': a['id'], 'at': a['at'], 'report': a.get('report')}
                             for a in record['attempts']],
            })


def exercise_by_id(exercise_id):
    if not isinstance(exercise_id, str) or exercise_id not in ALL_EXERCISES:
        raise ValueError('تمرین پیدا نشد.')
    return ALL_EXERCISES[exercise_id]


def progress_status(record):
    status = record.get('status')
    if status in {'not_started', 'in_progress', 'blocked'}:
        return status
    if record.get('report', {}).get('decision') == 'completed':
        return 'verified'
    if status == 'done':
        return 'done'
    return 'in_progress' if record.get('attempts') else 'not_started'


def active_exercise(data):
    return next((e for e in EXERCISES if progress_status(data['exercises'].get(e['id'], {})) not in {'done', 'verified'}), EXERCISES[-1])


def public_state(exercise_id=None):
    data = read_data()
    exercise = exercise_by_id(exercise_id) if exercise_id else active_exercise(data)
    record = data['exercises'].get(exercise['id'], {})
    catalog = []
    for item in EXERCISES:
        row = {k: item[k] for k in ('id', 'day', 'level', 'objectives', 'priority', 'topic', 'title', 'minutes', 'requires', 'setup')}
        saved = data['exercises'].get(item['id'], {})
        latest = (saved.get('attempts') or [{}])[-1]
        row.update(status=progress_status(saved), pending_review=saved.get('report', {}).get('decision') == 'pending',
                   feeling=saved.get('feeling', latest.get('feeling')))
        catalog.append(row)
    covered = {o for e in EXERCISES for o in e['objectives']}
    return {'exercise': exercise, 'record': record, 'catalog': catalog,
            'status': progress_status(record), 'recommended_id': active_exercise(data)['id'],
            'summary': {'total': len(catalog), 'done': sum(r['status'] in {'done', 'verified'} for r in catalog),
                        'verified': sum(r['status'] == 'verified' for r in catalog),
                        'minutes': sum(r['minutes'] for r in catalog), 'objective_count': len(OBJECTIVES),
                        'mapped_objectives': len(covered)},
            'coverage': [{**o, 'exercises': [e['id'] for e in EXERCISES if o['id'] in e['objectives']]} for o in OBJECTIVES],
            'history': [{'id': id, 'title': r.get('title'), 'report': r.get('report')}
                        for id, r in data['exercises'].items() if r.get('report')]}


def update_status(data, exercise, status):
    record = data['exercises'].setdefault(exercise['id'], {'title': exercise['title'], 'attempts': []})
    record['status'] = status
    record['status_at'] = datetime.now(timezone.utc).isoformat()
    return record


def open_exercise(exercise_id=None):
    data = read_data()
    exercise = active_exercise(data) if exercise_id is None else exercise_by_id(exercise_id)
    if progress_status(data['exercises'].get(exercise['id'], {})) == 'not_started':
        update_status(data, exercise, 'in_progress')
        atomic_json(DATA, data)
    return public_state(exercise['id'])


def set_status(payload):
    exercise = exercise_by_id(payload.get('exercise_id'))
    status = payload.get('status')
    if not isinstance(status, str) or status not in {'not_started', 'in_progress', 'done', 'blocked'}:
        raise ValueError('وضعیت نامعتبر است؛ تأیید فنی فقط با review انجام می‌شود.')
    data = read_data()
    update_status(data, exercise, status)
    atomic_json(DATA, data)
    return public_state(exercise['id'])


def submit(payload):
    data = read_data()
    exercise = exercise_by_id(payload.get('exercise_id'))
    text = payload.get('text', '')
    if not isinstance(text, str) or len(text.strip()) > 16000:
        raise ValueError('توضیح باید متن باشد و حداکثر ۱۶۰۰۰ کاراکتر داشته باشد.')
    text = text.strip()
    status = payload.get('status', '')
    engaging = payload.get('engaging', '')
    if not isinstance(status, str) or status not in {'', 'done', 'stuck', 'blocked', 'in_progress', 'not_started'}:
        raise ValueError('وضعیت نامعتبر است.')
    if not isinstance(engaging, str) or engaging not in {'', 'yes', 'somewhat', 'no'}:
        raise ValueError('بازخورد نامعتبر است.')
    feeling = payload.get('feeling')
    if feeling is not None and (not isinstance(feeling, str) or feeling not in {'know', 'weak'}):
        raise ValueError('حس تسلط نامعتبر است.')
    saved_status = 'blocked' if status in {'stuck', 'blocked'} else status or 'in_progress'
    record = update_status(data, exercise, saved_status)
    record['feeling'] = feeling
    if not text:
        if engaging:
            record['engaging'] = engaging
        atomic_json(DATA, data)
        return public_state(exercise['id'])

    now = record['status_at']
    attempt = {'id': uuid4().hex, 'at': now, 'text': text, 'status': status,
               'engaging': engaging, 'feeling': feeling, 'review': 'pending'}
    record['attempts'].append(attempt)
    # This is a receipt, not a technical judgement of arbitrary free text.
    record['report'] = {
        'exercise_id': exercise['id'], 'attempt_id': attempt['id'], 'at': now,
        'decision': 'pending', 'source': 'receipt', 'claimed_status': status,
        'summary': 'تلاش ثبت شد؛ ارزیابی فنی در انتظار review خروجی توسط coach است.',
        'next_action': 'در چت بگو تمرین را ثبت کردم؛ command و خروجی را می‌خوانم و قدم بعدی را مشخص می‌کنم.',
    }
    attempt['report'] = record['report'].copy()
    write_data(data)
    return public_state(exercise['id'])


def review_attempt(exercise_id, attempt_id, summary, next_action, decision):
    """Called by the coach after reading evidence; never exposed as auto-grading."""
    if decision not in {'completed', 'retry'}:
        raise ValueError('review decision must be completed or retry')
    if not isinstance(summary, str) or not summary.strip() or not isinstance(next_action, str) or not next_action.strip():
        raise ValueError('review needs an evidence-based summary and one next action')
    data = read_data()
    record = data['exercises'].get(exercise_id)
    if not record:
        raise ValueError('exercise has no submitted attempts')
    attempt = next((a for a in record['attempts'] if a['id'] == attempt_id), None)
    if not attempt:
        raise ValueError('attempt not found')
    report = {'exercise_id': exercise_id, 'attempt_id': attempt_id,
              'at': datetime.now(timezone.utc).isoformat(), 'source': 'coach',
              'decision': decision, 'summary': summary.strip(), 'next_action': next_action.strip()}
    attempt.update(review='reviewed', report=report)
    if record['attempts'][-1]['id'] == attempt_id:
        record['report'] = report
        record['status'] = 'done' if decision == 'completed' else 'blocked'
    write_data(data)
    return public_state(exercise_id)
