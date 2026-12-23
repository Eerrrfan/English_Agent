
import streamlit as st
import json
import csv
import io
import uuid
from pathlib import Path
from datetime import date, datetime, timedelta

# =====================================================
# 1. تنظیمات اولیه
# =====================================================

st.set_page_config(
    page_title="Leitner Box",
    page_icon="📦",
    layout="wide"
)

st.title("📦 سیستم هوشمند جعبه لایتنر")
st.caption("مدیریت و یادگیری هوشمند لغات انگلیسی")

DATA_FILE = Path(__file__).parent / "leitner_data.json"

INTERVALS = {
    1: 1,
    2: 2,
    3: 4,
    4: 8,
    5: 16
}

BOX_NAMES = {
    1: "یادگیری اولیه",
    2: "مرور دوم",
    3: "مرور سوم",
    4: "مرور چهارم",
    5: "تسلط"
}


# =====================================================
# 2. مدیریت دیتابیس JSON
# =====================================================

def default_data():
    return {
        "version": 1,
        "cards": [],
        "review_log": [],
        "settings": {
            "daily_goal": 20
        }
    }


def load_data():

    if not DATA_FILE.exists():
        return default_data()

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        data.setdefault("cards", [])
        data.setdefault("review_log", [])
        data.setdefault("settings", {"daily_goal": 20})

        for card in data["cards"]:
            card.setdefault("id", str(uuid.uuid4()))
            card.setdefault("box", 1)
            card.setdefault("created_at", date.today().isoformat())
            card.setdefault("next_review", date.today().isoformat())
            card.setdefault("example", "")
            card.setdefault("notes", "")
            card.setdefault("reviews", 0)
            card.setdefault("correct", 0)
            card.setdefault("wrong", 0)

        return data

    except (json.JSONDecodeError, OSError, TypeError):
        st.error("خطا در خواندن فایل دیتابیس JSON")
        return default_data()


def save_data():

    temp_file = DATA_FILE.with_suffix(".tmp")

    with open(temp_file, "w", encoding="utf-8") as file:
        json.dump(
            st.session_state.data,
            file,
            ensure_ascii=False,
            indent=4
        )

    temp_file.replace(DATA_FILE)


if "data" not in st.session_state:
    st.session_state.data = load_data()

data = st.session_state.data
cards = data["cards"]


# =====================================================
# 3. توابع کمکی
# =====================================================

def today():
    return date.today()


def find_card(card_id):

    for card in data["cards"]:
        if card["id"] == card_id:
            return card

    return None


def get_due_cards(selected_date):

    result = []

    for card in cards:

        next_date = date.fromisoformat(
            card["next_review"]
        )

        if next_date <= selected_date:
            result.append(card)

    return sorted(
        result,
        key=lambda c: (
            c["next_review"],
            c["box"],
            c["word"].lower()
        )
    )


def add_days(selected_date, days):

    return (
        selected_date + timedelta(days=days)
    ).isoformat()


def log_review(card, correct, reviewed_date):

    data["review_log"].append({
        "id": str(uuid.uuid4()),
        "card_id": card["id"],
        "word": card["word"],
        "was_correct": correct,
        "box_before": card["box"],
        "reviewed_at": reviewed_date.isoformat()
    })


# =====================================================
# 4. طراحی ظاهری
# =====================================================

st.markdown("""
<style>

@import url(
'https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;500;600;700;800&display=swap'
);

html, body, [class*="css"] {
    font-family: Vazirmatn, sans-serif;
}

.block-container {
    max-width: 1200px;
    padding-top: 2rem;
}

[data-testid="stMetric"] {
    background: rgba(128,128,128,0.08);
    border: 1px solid rgba(128,128,128,0.15);
    padding: 16px;
    border-radius: 14px;
}

.word-card {
    background: linear-gradient(
        135deg,
        rgba(30,100,180,0.15),
        rgba(30,100,180,0.04)
    );

    border: 1px solid rgba(70,130,200,0.25);
    border-radius: 20px;
    padding: 35px;
    text-align: center;
    margin: 15px 0;
}

.word-title {
    font-size: 44px;
    font-weight: 800;
    color: #2878c8;
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# 5. نوار کناری
# =====================================================

with st.sidebar:

    st.header("⚙️ تنظیمات")

    selected_date = st.date_input(
        "📅 تاریخ مرور",
        value=today()
    )

    daily_goal = st.number_input(
        "🎯 هدف روزانه",
        min_value=1,
        max_value=500,
        value=int(data["settings"].get("daily_goal", 20))
    )

    if daily_goal != data["settings"].get("daily_goal", 20):
        data["settings"]["daily_goal"] = int(daily_goal)
        save_data()

    st.divider()

    st.header("📊 وضعیت جعبه‌ها")

    for box_num in range(1, 6):

        count = sum(
            1 for card in cards
            if card["box"] == box_num
        )

        st.write(
            f"جعبه {box_num}: {count} کارت"
        )

    st.divider()

    st.header("💾 پشتیبان‌گیری")

    backup = json.dumps(
        data,
        ensure_ascii=False,
        indent=4
    ).encode("utf-8")

    st.download_button(
        "دانلود فایل JSON",
        data=backup,
        file_name="leitner_backup.json",
        mime="application/json",
        use_container_width=True
    )

    uploaded_file = st.file_uploader(
        "بازیابی اطلاعات",
        type=["json"]
    )

    if uploaded_file is not None:

        if st.button("بازیابی دیتابیس"):

            try:
                imported = json.loads(
                    uploaded_file.getvalue().decode("utf-8")
                )

                if not isinstance(imported, dict) or not isinstance(
                    imported.get("cards"), list
                ):
                    raise ValueError("ساختار فایل معتبر نیست.")

                imported.setdefault("review_log", [])
                imported.setdefault("settings", {"daily_goal": 20})

                st.session_state.data = imported
                save_data()

                st.success("اطلاعات بازیابی شد.")
                st.rerun()

            except Exception as error:
                st.error(f"خطا: {error}")


# =====================================================
# 6. داشبورد
# =====================================================

due = get_due_cards(selected_date)

total_cards = len(cards)

mastered = sum(
    1 for card in cards
    if card["box"] == 5
)

total_reviews = len(data["review_log"])

today_reviews = sum(
    1 for item in data["review_log"]
    if item["reviewed_at"] == selected_date.isoformat()
)

correct_total = sum(
    1 for item in data["review_log"]
    if item["was_correct"]
)

success_rate = (
    correct_total / total_reviews * 100
    if total_reviews else 0
)

col1, col2, col3, col4, col5 = st.columns(5)

col1.metric("📚 کل لغات", total_cards)
col2.metric("⏰ مرورهای امروز", len(due))
col3.metric("🏆 تسلط", mastered)
col4.metric("🔁 تعداد مرور", total_reviews)
col5.metric("🎯 موفقیت", f"{success_rate:.0f}%")

st.progress(
    min(today_reviews / max(int(daily_goal), 1), 1.0)
)

st.caption(
    f"هدف روزانه: {today_reviews} از {daily_goal} مرور"
)

st.divider()


# =====================================================
# 7. تب‌های اصلی
# =====================================================

tab1, tab2, tab3, tab4 = st.tabs([
    "🧠 مرور لغات",
    "📝 مدیریت لغات",
    "📈 آمار",
    "❔ راهنما"
])


# =====================================================
# 8. مرور لغات
# =====================================================

with tab1:

    st.subheader("🧠 برنامه مرور")

    current_due = get_due_cards(selected_date)

    if not current_due:

        st.success(
            "🎉 هیچ کارتی برای مرور در این تاریخ وجود ندارد."
        )

    else:

        card = current_due[0]

        st.info(
            f"جعبه {card['box']} | {BOX_NAMES[card['box']]}"
        )

        st.markdown(
            f"""
            <div class="word-card">
                <div>کلمه انگلیسی</div>
                <div class="word-title">
                    {card['word']}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        with st.expander("نمایش معنی و مثال"):

            st.success(
                f"معنی: {card['meaning']}"
            )

            if card.get("example"):
                st.write(
                    f"مثال: {card['example']}"
                )

            if card.get("notes"):
                st.write(
                    f"یادداشت: {card['notes']}"
                )

        st.write(
            f"کارت {1} از {len(current_due)}"
        )

        col1, col2 = st.columns(2)

        with col1:

            if st.button(
                "✅ بلد بودم",
                type="primary",
                use_container_width=True
            ):

                old_box = card["box"]

                card["reviews"] += 1
                card["correct"] += 1

                log_review(
                    card,
                    True,
                    selected_date
                )

                if old_box < 5:

                    card["box"] = old_box + 1

                    card["next_review"] = add_days(
                        selected_date,
                        INTERVALS[card["box"]]
                    )

                    st.toast(
                        f"کارت به جعبه {card['box']} منتقل شد."
                    )

                else:

                    card["next_review"] = add_days(
                        selected_date,
                        INTERVALS[5]
                    )

                    st.toast(
                        "کارت در جعبه ۵ باقی ماند."
                    )

                save_data()
                st.rerun()

        with col2:

            if st.button(
                "❌ بلد نبودم",
                use_container_width=True
            ):

                card["reviews"] += 1
                card["wrong"] += 1

                log_review(
                    card,
                    False,
                    selected_date
                )

                card["box"] = 1

                card["next_review"] = add_days(
                    selected_date,
                    INTERVALS[1]
                )

                save_data()

                st.toast(
                    "کارت به جعبه ۱ برگشت."
                )

                st.rerun()

        with st.expander("مشاهده صف مرور"):

            for index, item in enumerate(
                current_due,
                start=1
            ):

                st.write(
                    f"{index}. {item['word']} | جعبه {item['box']}"
                )


# =====================================================
# 9. مدیریت لغات
# =====================================================

with tab2:

    st.subheader("➕ افزودن لغت")

    with st.form(
        "add_word",
        clear_on_submit=True
    ):

        col1, col2 = st.columns(2)

        with col1:

            word = st.text_input(
                "کلمه انگلیسی"
            )

            meaning = st.text_input(
                "معنی فارسی"
            )

        with col2:

            example = st.text_input(
                "مثال انگلیسی"
            )

            notes = st.text_input(
                "یادداشت"
            )

        submitted = st.form_submit_button(
            "افزودن کلمه",
            type="primary"
        )

        if submitted:

            word = word.strip()
            meaning = meaning.strip()

            if not word or not meaning:

                st.error(
                    "کلمه و معنی الزامی هستند."
                )

            elif any(
                c["word"].casefold() == word.casefold()
                for c in cards
            ):

                st.warning(
                    "این کلمه قبلاً ثبت شده است."
                )

            else:

                cards.append({

                    "id": str(uuid.uuid4()),

                    "word": word,
                    "meaning": meaning,

                    "example": example.strip(),
                    "notes": notes.strip(),

                    "box": 1,

                    "next_review": today().isoformat(),
                    "created_at": today().isoformat(),

                    "reviews": 0,
                    "correct": 0,
                    "wrong": 0

                })

                save_data()

                st.success(
                    "کلمه با موفقیت اضافه شد."
                )

                st.rerun()

    st.divider()

    st.subheader("🔎 جست‌وجوی لغات")

    search = st.text_input(
        "جست‌وجو در کلمات و معانی"
    )

    box_filter = st.selectbox(
        "انتخاب جعبه",
        ["همه", 1, 2, 3, 4, 5]
    )

    filtered = [

        card for card in cards

        if (
            not search
            or search.casefold() in card["word"].casefold()
            or search.casefold() in card["meaning"].casefold()
        )

        and (
            box_filter == "همه"
            or card["box"] == box_filter
        )

    ]

    st.caption(
        f"{len(filtered)} کلمه پیدا شد."
    )

    for item in filtered:

        with st.expander(
            f"{item['word']} | {item['meaning']} | جعبه {item['box']}"
        ):

            st.write(
                f"تاریخ مرور: {item['next_review']}"
            )

            st.write(
                f"مرورها: {item['reviews']} | درست: {item['correct']} | غلط: {item['wrong']}"
            )

            with st.form(
                f"edit_{item['id']}"
            ):

                edit_word = st.text_input(
                    "کلمه",
                    value=item["word"]
                )

                edit_meaning = st.text_input(
                    "معنی",
                    value=item["meaning"]
                )

                edit_example = st.text_input(
                    "مثال",
                    value=item.get("example", "")
                )

                edit_notes = st.text_input(
                    "یادداشت",
                    value=item.get("notes", "")
                )

                edit_box = st.selectbox(
                    "جعبه",
                    [1, 2, 3, 4, 5],
                    index=item["box"] - 1
                )

                edit_date = st.date_input(
                    "تاریخ مرور بعدی",
                    value=date.fromisoformat(
                        item["next_review"]
                    )
                )

                save_edit = st.form_submit_button(
                    "ذخیره تغییرات"
                )

                if save_edit:

                    if not edit_word.strip() or not edit_meaning.strip():

                        st.error(
                            "کلمه و معنی الزامی هستند."
                        )

                    else:

                        item["word"] = edit_word.strip()
                        item["meaning"] = edit_meaning.strip()
                        item["example"] = edit_example.strip()
                        item["notes"] = edit_notes.strip()
                        item["box"] = edit_box

                        item["next_review"] = edit_date.isoformat()

                        save_data()

                        st.success(
                            "تغییرات ذخیره شد."
                        )

                        st.rerun()

            if st.button(
                "🗑️ حذف کلمه",
                key=f"delete_{item['id']}"
            ):

                data["cards"] = [
                    c for c in data["cards"]
                    if c["id"] != item["id"]
                ]

                save_data()

                st.warning(
                    "کلمه حذف شد."
                )

                st.rerun()

    st.divider()

    st.subheader("📥 خروجی Excel-compatible CSV")

    output = io.StringIO()

    writer = csv.writer(output)

    writer.writerow([
        "Word",
        "Meaning",
        "Example",
        "Notes",
        "Box",
        "Next Review",
        "Reviews",
        "Correct",
        "Wrong"
    ])

    for card in cards:

        writer.writerow([
            card["word"],
            card["meaning"],
            card.get("example", ""),
            card.get("notes", ""),
            card["box"],
            card["next_review"],
            card["reviews"],
            card["correct"],
            card["wrong"]
        ])

    st.download_button(
        "دانلود CSV",
        data="\ufeff" + output.getvalue(),
        file_name="leitner_words.csv",
        mime="text/csv"
    )


# =====================================================
# 10. آمار و گزارش
# =====================================================

with tab3:

    st.subheader("📈 آمار یادگیری")

    if cards:

        cols = st.columns(5)

        for index, box_num in enumerate(
            range(1, 6)
        ):

            count = sum(
                1 for c in cards
                if c["box"] == box_num
            )

            cols[index].metric(
                f"جعبه {box_num}",
                count
            )

        st.divider()

        st.subheader("عملکرد هر کلمه")

        for card in cards:

            attempts = (
                card["correct"] + card["wrong"]
            )

            rate = (
                card["correct"] / attempts
                if attempts else 0
            )

            st.write(
                f"**{card['word']}** — {card['correct']} پاسخ درست از {attempts}"
            )

            st.progress(rate)

    else:

        st.info(
            "هنوز لغتی ثبت نشده است."
        )

    st.divider()

    st.subheader("آخرین مرورها")

    recent = list(
        reversed(data["review_log"][-20:])
    )

    if recent:

        for item in recent:

            status = (
                "✅ درست"
                if item["was_correct"]
                else "❌ اشتباه"
            )

            st.write(
                f"{item['reviewed_at']} | {item['word']} | {status} | جعبه {item['box_before']}"
            )

    else:

        st.caption(
            "هنوز مروری ثبت نشده است."
        )


# =====================================================
# 11. راهنما
# =====================================================

with tab4:

    st.subheader("📖 نحوه عملکرد جعبه لایتنر")

    st.markdown("""
    ### قوانین سیستم

    1. هر کلمه جدید وارد جعبه ۱ می‌شود.
    2. پاسخ درست باعث انتقال به جعبه بعدی می‌شود.
    3. پاسخ اشتباه باعث بازگشت به جعبه ۱ می‌شود.
    4. کارت جعبه ۵ بعد از پاسخ درست در همان جعبه می‌ماند.

    ### فاصله مرورها

    | جعبه | فاصله مرور |
    |---|---|
    | ۱ | ۱ روز |
    | ۲ | ۲ روز |
    | ۳ | ۴ روز |
    | ۴ | ۸ روز |
    | ۵ | ۱۶ روز |

    ### ذخیره اطلاعات

    اطلاعات در فایل `leitner_data.json` ذخیره می‌شوند.

    برای حفظ اطلاعات، فایل JSON را حذف نکنید.

    برای انتقال اطلاعات به سیستم دیگر، از بخش پشتیبان‌گیری استفاده کنید.
    """)


# =====================================================
# پایان برنامه
# =====================================================

st.divider()

st.caption(
    "Leitner Box | نسخه حرفه‌ای | JSON Database"
)
