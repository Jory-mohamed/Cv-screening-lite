import streamlit as st
import pandas as pd
from io import BytesIO
from PyPDF2 import PdfReader
from docx import Document
from rapidfuzz import fuzz

# إعداد الصفحة
st.set_page_config(page_title="CV Screening (Lite)", layout="wide")

# ======== وظائف مساعدة ========
def read_pdf(file):
    try:
        reader = PdfReader(file)
        return "\n".join([page.extract_text() or "" for page in reader.pages])
    except Exception:
        return ""

def read_docx(file):
    try:
        doc = Document(file)
        return "\n".join([p.text for p in doc.paragraphs])
    except Exception:
        return ""

def extract_text(file):
    name = file.name.lower()
    if name.endswith(".pdf"):
        return read_pdf(file)
    elif name.endswith(".docx"):
        return read_docx(file)
    elif name.endswith(".txt"):
        return file.read().decode("utf-8", errors="ignore")
    else:
        return ""

def yes_no(flag):
    return "✅" if flag else "❌"

# ======== الهيدر ========
left, right = st.columns([3,2])
with left:
    st.title("CV Screening (Lite)")
    st.caption("ارفع سير ذاتية → حدّد المتطلبات (تخصص/جامعة/جنسية) → فرز سريع + تنزيل CSV")
with right:
    st.info("نسخة خفيفة للمبتدئين، شكل مرتب ونتائج واضحة.", icon="✨")

st.divider()

# ======== تبويبات ========
tab1, tab2, tab3 = st.tabs(["1) المتطلبات", "2) رفع السير الذاتية", "3) النتائج"])

with tab1:
    st.subheader("اختر المتطلبات")
    c1, c2 = st.columns(2)

    with c1:
        specialization = st.selectbox(
            "التخصص المطلوب",
            ["نظم معلومات إدارية", "علوم حاسب", "هندسة مدنية", "إدارة أعمال", "أخرى"],
            index=0
        )
        if specialization == "أخرى":
            specialization = st.text_input("اكتب التخصص", placeholder="مثال: ذكاء اصطناعي")

        university = st.selectbox(
            "الجامعة المطلوبة",
            ["جامعة الملك سعود", "جامعة الأميرة نورة", "جامعة جدة", "جامعة الملك عبدالعزيز", "أخرى"],
            index=0
        )
        if university == "أخرى":
            university = st.text_input("اكتب الجامعة", placeholder="مثال: جامعة الملك فهد للبترول والمعادن")

    with c2:
        nationality = st.selectbox(
            "الجنسية المطلوبة",
            ["سعودي", "سعودية", "غير ذلك"],
            index=0
        )
        if nationality == "غير ذلك":
            nationality = st.text_input("اكتب الجنسية", placeholder="مثال: أردني/مصرية ...")

        st.caption("🔎 المطابقة تستخدم Fuzzy Matching لتسامح الأخطاء الإملائية.")

with tab2:
    st.subheader("ارفع السير الذاتية")
    files = st.file_uploader(
        "اختاري ملفات PDF/DOCX/TXT (ممكن عدة ملفات معًا)",
        type=["pdf","docx","txt"],
        accept_multiple_files=True
    )
    MAX_FILES = 50
    if files and len(files) > MAX_FILES:
        st.warning(f"عدد الملفات كبير ({len(files)}). يُفضّل حتى {MAX_FILES} ملف في الدفعة.", icon="⚠️")

    run = st.button("ابدأ الفرز الآن", type="primary")

with tab3:
    st.subheader("النتائج")
    placeholder = st.empty()

# ======== المنطق ========
if run:
    if not files:
        st.warning("ارفعي سير ذاتية أولًا.", icon="📄")
        st.stop()

    if not (specialization and university and nationality):
        st.warning("تأكدي من تعبئة التخصص والجامعة والجنسية.", icon="✍️")
        st.stop()

    results = []
    total = len(files)
    progress = st.progress(0, text="جاري القراءة والفرز...")

    for i, f in enumerate(files, start=1):
        text = extract_text(f).lower()

        # مطابقة متسامحة
        spec_ok = fuzz.partial_ratio(specialization.lower(), text) >= 80 if specialization else False
        uni_ok  = fuzz.partial_ratio(university.lower(), text) >= 80 if university else False
        nat_ok  = fuzz.partial_ratio(nationality.lower(), text) >= 80 if nationality else False

        # درجة بسيطة: كل شرط 33.3 نقطة
        score = (int(spec_ok) + int(uni_ok) + int(nat_ok)) / 3 * 100

        results.append({
            "CV": f.name,
            "التخصص": yes_no(spec_ok),
            "الجامعة": yes_no(uni_ok),
            "الجنسية": yes_no(nat_ok),
            "الدرجة (0-100)": round(score, 1),
        })

        progress.progress(i/total, text=f"تمت معالجة {i}/{total}")

    df = pd.DataFrame(results).sort_values("الدرجة (0-100)", ascending=False)
    with tab3:
        placeholder.dataframe(df, use_container_width=True, height=420)

        csv_bytes = df.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            "تنزيل النتائج CSV",
            data=csv_bytes,
            file_name="cv_screening_results.csv",
            mime="text/csv"
        )

    st.success("تم الفرز ✅")

else:
    with tab3:
        st.info("بعد تحديد المتطلبات ورفع الملفات، اضغطي **ابدأ الفرز الآن** وستظهر النتائج هنا.", icon="👆")
