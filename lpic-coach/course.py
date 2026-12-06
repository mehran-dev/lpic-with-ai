"""Ten-question stages. The mentor adds each next stage after reviewing feedback."""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import json
import os
import tempfile

DATA = Path(__file__).with_name("course-progress.json")


def question(id, topic, scope, prompt, options, correct, concept, example, practice):
    return dict(id=id, topic=topic, scope=scope, prompt=prompt, options=options,
                correct=correct, concept=concept, example=example, practice=practice)


STAGES = [{
    "id": "diagnostic-01", "title": "نقطهٔ شروع من در لینوکس",
    "intro": "۱۰ سؤال برای پیدا کردن نقطهٔ شروع آموزش. بدون جست‌وجو جواب بده؛ «نمی‌دانم» هم پاسخ مفیدی است. برای هر سؤال می‌توانی دلیل انتخابت را بنویسی.",
    "kind": "diagnostic", "lesson": [],
    "questions": [
        question("q01", "مسیر و فایل", "LPIC-1 · 103.3",
                 "در /srv/app هستی. کدام فرمان فایل‌های مخفی را همراه مالک، مجوز و اندازه نشان می‌دهد؟",
                 ["pwd", "ls -la", "cd -", "ls -d"], 1,
                 "نامی که با نقطه شروع می‌شود معمولاً در نمایش عادی ls پنهان است. گزینهٔ -a آن را نشان می‌دهد و -l اطلاعات کامل هر ورودی را می‌دهد.",
                 "pwd\nls -la /srv/app", "اگر فقط فایل .env را با جزئیات بخواهی، چه فرمانی می‌نویسی؟"),
        question("q02", "جریان‌های شل", "LPIC-1 · 103.4",
                 "در فرمان backup >out.log 2>err.log، پیام‌های خطای استاندارد کجا می‌روند؟",
                 ["out.log", "هر دو فایل", "err.log", "فقط ترمینال"], 2,
                 "هر فرایند ورودی استاندارد ۰، خروجی استاندارد ۱ و خطای استاندارد ۲ دارد. > خروجی ۱ و 2> خروجی ۲ را هدایت می‌کند. ترتیب هدایت‌ها هم مهم است.",
                 "backup >out.log 2>err.log\n# ادغام خطا با خروجی در فایل:\nbackup >all.log 2>&1", "فرق > با >> در اجرای دوبارهٔ فرمان چیست؟"),
        question("q03", "مجوزها", "LPIC-1 · 104.5",
                 "فایلی متعلق به deploy:ops با مجوز -rwxr-x--- است. sara عضو ops است و مالک نیست؛ با فرض نبود ACL و محدودیت دیگر، چه دسترسی دارد؟",
                 ["خواندن، نوشتن و اجرا", "فقط خواندن", "هیچ دسترسی", "خواندن و اجرا"], 3,
                 "سه دستهٔ rwx به‌ترتیب مالک، گروه و دیگران‌اند. برای عضو گروه ops، دستهٔ r-x اعمال می‌شود: خواندن و اجرا مجاز، نوشتن غیرمجاز است.",
                 "rwx | r-x | ---\n 7  |  5  |  0\n# مجوز فایل: 750", "مجوز 640 برای عضو گروه چه دسترسی‌ای ایجاد می‌کند؟"),
        question("q04", "بسته‌ها", "LPIC-1 · 102.4",
                 "در Debian/Ubuntu، کدام فرمان بستهٔ محلی app.deb را نصب می‌کند و برای حل وابستگی‌ها از مخازن تنظیم‌شده کمک می‌گیرد؟",
                 ["sudo apt install ./app.deb", "tar -xf app.deb", "chmod +x app.deb", "dpkg -L app.deb"], 0,
                 "بسته مجموعه‌ای از فایل‌ها و اطلاعات وابستگی است. apt می‌تواند فایل محلی را نصب و وابستگی‌های موجود در مخازن را حل کند؛ dpkg -i به‌تنهایی وابستگی گم‌شده را دانلود نمی‌کند.",
                 "apt show bash\ndpkg -L bash\n# اولی اطلاعات بسته؛ دومی فهرست فایل‌های بستهٔ نصب‌شده", "برای پیدا کردن بستهٔ مالک /bin/bash از کدام گزینهٔ dpkg کمک می‌گیری؟"),
        question("q05", "فایل‌سیستم و mount", "LPIC-1 · 104.3",
                 "lsblk -f برای /dev/sdb1 نوع ext4 و UUID نشان می‌دهد، ولی MOUNTPOINTS خالی است. کدام نتیجه درست است؟",
                 ["دیسک حتماً خراب است", "پارتیشن حتماً خالی است", "فایل‌سیستم شناسایی شده، اما در این خروجی mount نیست", "باید فوراً فرمت شود"], 2,
                 "پارتیشن بخشی از دیسک است، فایل‌سیستم ساختار ذخیرهٔ فایل‌ها و mountpoint پوشهٔ نمایش محتوای آن است. شناسایی فایل‌سیستم با mount شدن یکی نیست.",
                 "lsblk -f\nfindmnt /mnt/data\ncat /etc/fstab\n# این فرمان‌ها وضعیت و تنظیمات را می‌خوانند.", "برای mount شدن پس از reboot، چرا UUID در fstab از نامی مانند sdb1 پایدارتر است؟"),
        question("q06", "سرویس و لاگ", "LPIC-1 · 101.3، 108.2",
                 "SSH برقرار است، اما api.service وضعیت failed دارد. کدام جفت فرمان مستقیم‌تر به علت خرابی همین سرویس کمک می‌کند؟",
                 ["lsusb و lspci", "systemctl status api و journalctl -u api -n 50", "df -h و du -sh /home", "uname -r و hostname"], 1,
                 "systemctl وضعیت واحد را نشان می‌دهد؛ journalctl -u لاگ همان واحد را جدا می‌کند. failed بودن برنامه الزاماً مشکل بوت کل ماشین نیست.",
                 "systemctl status api --no-pager\njournalctl -u api -n 50 --no-pager", "اگر لاگ بگوید فایل تنظیمات پیدا نشد، قبل از restart چه چیزی را بررسی می‌کنی؟"),
        question("q07", "شبکه و DNS", "LPIC-1 · 109.2، 109.3",
                 "getent hosts api.internal یک IP می‌دهد، اما curl برای پورت سرویس Connection refused برمی‌گرداند. کدام برداشت دقیق‌تر است؟",
                 ["DNS حتماً خراب است", "سرویس حتماً سالم است", "گواهی TLS حتماً منقضی شده", "حل نام انجام شده؛ listener، پورت و رد شدن اتصال باید بررسی شوند"], 3,
                 "حل نام، دسترس‌پذیری TCP و سلامت برنامه سه آزمون جدا هستند. refused یعنی اتصال فعالانه رد شده؛ نبود listener یا firewall با REJECT می‌تواند علت باشد.",
                 "getent hosts api.internal\n# روی سرور مقصد:\nss -lntp", "چرا سرویسی که فقط روی 127.0.0.1 گوش می‌دهد مستقیماً از ماشین دیگر در دسترس نیست؟"),
        question("q08", "زمان‌بندی", "LPIC-1 · 107.2",
                 "در crontab کاربر، عبارت 30 2 * * * /home/me/backup.sh چه زمانی اجرا می‌شود؟",
                 ["هر روز ساعت ۰۲:۳۰ در منطقهٔ زمانی مورد استفادهٔ cron", "هر ۳۰ ثانیه", "فقط دوم ماه ساعت ۳۰", "هر دو ساعت و نیم"], 0,
                 "پنج فیلد cron به‌ترتیب دقیقه، ساعت، روز ماه، ماه و روز هفته‌اند. محیط cron معمولاً با ترمینال فرق دارد؛ مسیر کامل فرمان‌ها و ثبت خروجی به عیب‌یابی کمک می‌کند.",
                 "# minute hour day month weekday\n30 2 * * * /home/me/backup.sh >>/home/me/backup.log 2>&1", "اگر اسکریپت دستی اجرا شود ولی در cron شکست بخورد، چه دو تفاوت محیطی را بررسی می‌کنی؟"),
        question("q09", "LVM", "LPIC-2 · 204.3",
                 "در LVM کدام ترتیب رابطهٔ درست اجزا را از زیرساخت به فضای منطقی نشان می‌دهد؟",
                 ["LV سپس PV سپس VG", "VG سپس فایل سپس PV", "PV سپس VG سپس LV؛ بعد فایل‌سیستم روی LV", "فایل‌سیستم سپس RAM سپس LV"], 2,
                 "PV فضای فیزیکی معرفی‌شده به LVM است. VG چند PV را در یک مخزن جمع می‌کند. LV سهمی منطقی از این مخزن است. بزرگ شدن LV به‌تنهایی الزاماً فایل‌سیستم را بزرگ نمی‌کند.",
                 "pvs\nvgs\nlvs\nlsblk -f\n# مشاهدهٔ لایه‌های ذخیره‌سازی", "چرا بعد از افزایش اندازهٔ LV باید وضعیت و اندازهٔ فایل‌سیستم را هم بررسی کرد؟"),
        question("q10", "وب و reverse proxy", "LPIC-2 · 208.1، 208.2",
                 "Nginx خطای 502 می‌دهد و لاگش می‌گوید connect() failed (111: Connection refused) while connecting to upstream. اولین بررسی مستقیم کدام است؟",
                 ["حذف همهٔ لاگ‌ها", "وضعیت برنامهٔ upstream، پورت و آدرس تنظیم‌شدهٔ آن", "فرمت دیسک Nginx", "تعویض رمز همهٔ کاربران"], 1,
                 "reverse proxy درخواست را به برنامهٔ upstream می‌فرستد. این لاگ مشخصاً از شکست برقراری اتصال به upstream می‌گوید؛ وضعیت برنامه و تطابق آدرس و پورت را بررسی کن.",
                 "# روی میزبان پراکسی، با آدرس واقعی upstream:\ncurl -v http://127.0.0.1:8080/health\nss -lntp", "اگر پاسخ مستقیم upstream سالم باشد ولی Nginx هنوز 502 بدهد، بعد کدام تنظیم یا لاگ را بررسی می‌کنی؟"),
    ],
}]


from stage_two import build_stage

STAGES.append(build_stage(question))


def read_progress():
    if DATA.exists():
        return json.loads(DATA.read_text(encoding="utf-8"))
    return {"version": 2, "stages": {}}


def atomic_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        name = handle.name
    os.replace(name, path)


def write_progress(data):
    atomic_json(DATA, data)
    for stage_id, record in data["stages"].items():
        if record.get("report"):
            atomic_json(DATA.parent / "reports" / f"{stage_id}.json", record["report"])


def stage_by_id(stage_id):
    stage = next((s for s in STAGES if s["id"] == stage_id), None)
    if stage is None:
        raise ValueError("مرحله پیدا نشد")
    return stage


def current_stage(data):
    for stage in STAGES:
        record = data["stages"].get(stage["id"], {})
        if not (record.get("result") and (record.get("feedback") or record.get("result", {}).get("mentor_review") == "reviewed")):
            return stage
    return STAGES[-1]


def public_state(stage_id=None):
    data = read_progress()
    stage = stage_by_id(stage_id) if stage_id else current_stage(data)
    public = deepcopy(stage)
    for item in public["questions"]:
        for key in ("correct", "concept", "example", "practice"):
            item.pop(key)
    record = deepcopy(data["stages"].get(stage["id"], {}))
    return {"stage": public, "record": record, "current_stage_id": current_stage(data)["id"],
            "history": [{"id": s["id"], "title": s["title"],
                         "score": data["stages"].get(s["id"], {}).get("result", {}).get("score"),
                         "report": data["stages"].get(s["id"], {}).get("report"),
                         "feedback_received": bool(data["stages"].get(s["id"], {}).get("feedback"))}
                        for s in STAGES]}


def validate_answers(stage, answers, complete=False):
    if not isinstance(answers, dict) or set(answers) - {q["id"] for q in stage["questions"]}:
        raise ValueError("پاسخ‌های آزمون نامعتبرند")
    if complete and len(answers) != 10:
        raise ValueError("هر ۱۰ سؤال را پاسخ بده؛ می‌توانی «نمی‌دانم» را انتخاب کنی")
    clean = {}
    for key, answer in answers.items():
        if not isinstance(answer, dict):
            raise ValueError("ساختار پاسخ نامعتبر است")
        choice, reason = answer.get("choice"), answer.get("reason", "")
        if type(choice) is not int or choice not in (-1, 0, 1, 2, 3):
            raise ValueError("گزینهٔ پاسخ نامعتبر است")
        if not isinstance(reason, str) or len(reason) > 2000:
            raise ValueError("دلیل پاسخ حداکثر ۲۰۰۰ نویسه است")
        # Only an explicitly omitted feeling on 'don't know' gets the automatic weak mark.
        # Explicit null means the learner cleared both marks and must stay neutral.
        if "feeling" in answer:
            feeling = answer["feeling"]
        elif "confidence" in answer:
            confidence = answer["confidence"]
            if not isinstance(confidence, str) or confidence not in {"sure", "unsure"}:
                raise ValueError("اطمینان قدیمی نامعتبر است")
            feeling = "know" if confidence == "sure" else None
        else:
            feeling = "weak" if choice == -1 else None
        if feeling is not None and (not isinstance(feeling, str) or feeling not in {"know", "weak"}):
            raise ValueError("حس تسلط باید بلدم، احساس ضعف یا بدون انتخاب باشد")
        clean[key] = dict(choice=choice, reason=reason.strip(), feeling=feeling)
    return clean


def review_question(question, answer):
    return {**question, "answer": deepcopy(answer), "is_correct": answer["choice"] == question["correct"]}


def create_report(stage, result):
    reviews = result["reviews"]
    correct = [q["topic"] for q in reviews if q["is_correct"]]
    wrong = [q["topic"] for q in reviews if not q["is_correct"] and q["answer"]["choice"] != -1]
    unknown = [q["topic"] for q in reviews if q["answer"]["choice"] == -1]
    felt_weak = [q["topic"] for q in reviews if q["answer"].get("feeling") == "weak"]
    focus = list(dict.fromkeys(wrong + unknown + felt_weak))
    return {
        "stage_id": stage["id"], "title": stage["title"], "at": result["at"],
        "source": "automatic", "score": result["score"], "total": 10,
        "level": "گزارش عملکرد همین مرحله؛ ارزیابی تشریحی مربی در انتظار بررسی",
        "summary": f"{result['score']} پاسخ درست از ۱۰ پیش‌بینی اولیه ثبت شد. توضیح‌ها بعد از هر پاسخ ارائه شده‌اند؛ این نمره یادگیری پس از توضیح را اندازه نمی‌گیرد.",
        "strengths": list(dict.fromkeys(correct)),
        "gaps": [*(f"پاسخ نادرست: {t}" for t in dict.fromkeys(wrong)),
                 *(f"هنوز نمی‌دانستم: {t}" for t in dict.fromkeys(unknown)),
                 *(f"خودت احساس ضعف داشتی: {t}" for t in dict.fromkeys(felt_weak))],
        "next_steps": focus or ["انتقال مفهوم به یک سناریوی تازه و توضیح دلیل، برای سنجش عمق یادگیری"],
        "preferences": [],
        "evidence": [{"id": q["id"], "topic": q["topic"],
                      "status": "درست" if q["is_correct"] else "نمی‌دانستم" if q["answer"]["choice"] == -1 else "نیاز به مرور",
                      "note": "دلیل تشریحی در پرونده ذخیره شده و هنوز توسط مربی خوانده نشده است.",
                      "feeling": q["answer"].get("feeling")}
                     for q in reviews],
        "limits": "این گزارش سطح مدرک یا آمادگی کامل LPIC را تعیین نمی‌کند. خوداظهاری بلدم/ضعف از درستی پاسخ جداست؛ بدون انتخاب، خنثی است.",
    }


def finish(stage, record, now):
    reviews = [review_question(q, record["answers"][q["id"]]) for q in stage["questions"]]
    weak = list(dict.fromkeys(q["topic"] for q in reviews if not q["is_correct"]))
    record["result"] = {
        "at": now, "title": stage["title"], "score": sum(q["is_correct"] for q in reviews),
        "total": 10, "reviews": reviews, "weak_topics": weak,
        "next_focus": weak[:3] or ["تمرین انتقال به سناریوی تازه"], "mentor_review": "pending",
        "note": "نمره برای پیش‌بینی اولیهٔ گزینه‌هاست. احساس تسلط نمره ندارد و دلیل‌های تشریحی را مربی در چت می‌خواند.",
    }
    record["report"] = create_report(stage, record["result"])


def update(payload, action):
    data = read_progress()
    stage = stage_by_id(payload.get("stage_id"))
    record = data["stages"].setdefault(stage["id"], {})
    if action != "feedback" and stage["id"] != current_stage(data)["id"]:
        raise ValueError("این مرحله فعال نیست؛ صفحه را تازه کن")
    now = datetime.now(timezone.utc).isoformat()
    if action in {"draft", "submit", "answer"}:
        if record.get("result"):
            raise ValueError("این مرحله ثبت شده؛ گزارش و بازخورد را ادامه بده")
        if action == "answer":
            question_id = payload.get("question_id")
            if not isinstance(question_id, str) or question_id not in {q["id"] for q in stage["questions"]}:
                raise ValueError("سؤال نامعتبر است")
            answer = validate_answers(stage, {question_id: payload.get("answer")})[question_id]
            answers = record.setdefault("answers", {})
            revealed = record.setdefault("revealed", {})
            if question_id in revealed:
                if answers[question_id] != answer:
                    raise ValueError("پیش‌بینی اولیه ثبت شده؛ پس از دیدن توضیح تغییر نمی‌کند")
                return public_state(stage["id"])
            answers[question_id] = answer
            question = next(q for q in stage["questions"] if q["id"] == question_id)
            revealed[question_id] = review_question(question, answer)
            if len(revealed) == 10:
                finish(stage, record, now)
        else:
            answers = validate_answers(stage, payload.get("answers"), action == "submit")
            revealed = record.get("revealed", {})
            for key in revealed:
                if key not in answers or answers[key] != record["answers"][key]:
                    raise ValueError("پاسخی که توضیحش دیده شده قابل تغییر نیست")
            record["answers"] = answers
            if action == "submit":
                finish(stage, record, now)
        record["updated_at"] = now
    elif action == "feedback":
        if not record.get("result"):
            raise ValueError("اول ۱۰ سؤال را پاسخ بده")
        fields = {"difficulty": {"easy", "right", "hard"}, "pace": {"slower", "same", "faster"},
                  "clarity": {"clear", "mixed", "unclear"}}
        feedback = {}
        for key, values in fields.items():
            value = payload.get(key, "")
            if not isinstance(value, str) or (value and value not in values):
                raise ValueError("مقدار بازخورد نامعتبر است")
            feedback[key] = value
        comment = payload.get("comment", "")
        if not isinstance(comment, str) or len(comment) > 4000:
            raise ValueError("متن بازخورد حداکثر ۴۰۰۰ نویسه است")
        feedback.update(comment=comment.strip(), at=now)
        record["feedback"] = feedback
    else:
        raise ValueError("عملیات نامعتبر است")
    write_progress(data)
    return public_state(stage["id"])
