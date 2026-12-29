import random

import lightgbm as lgb
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="המלצות לקוסמטיקאית", page_icon="💆", layout="wide")
st.markdown("<style>.stApp {direction: rtl; text-align: right;}</style>", unsafe_allow_html=True)

# category keyword -> (up-sell, cross-sell, home care), each (name, price)
OFFERS = {
    "יוקרה": [("חבילת מזותרפיה וסרום זהב 24K", 950), ("טיפול עיניים להפחתת קמטוטים", 400), ("קרם לילה משקם ברטינול", 480)],
    "אקספרס": [("טיפול פוטותרפיה מהיר ומארז אמפולות", 650), ("מסיכת לחות אקספרס", 250), ("קרם יום אקטיבי מגן ומזין", 320)],
    "אורגניים": [("פילינג אנזימטי טבעי ומסיכת הזנה", 700), ("עיסוי פנים לימפטי עם אבני ג'ייד", 300), ("סרום לחות אורגני קלנדולה", 350)],
    "ניקוי": [("טיפול לחות עמוק והגנת UV אקטיבית", 600), ("ניקוי פילינג אולטרסוני מטהר", 280), ("ג'ל ניקוי מקציף לעור ספורטיבי", 190)],
}
LABELS = ["Up-Sell", "Cross-Sell", "Home Care"]

N = 5000
# (lifestyle, category, weight, spend mean, spend sd, freq mean, freq sd, short label)
SEGMENTS = [
    ("קריירה עמוסה (צריכה פתרונות מהירים ואפקטיביים)", "טיפול אקספרס ומוצרי טיפוח ביתיים", .35, 8.5, 1.6, 1.2, .30, "קריירה עמוסה"),
    ("ספורטיבית (נחשפת הרבה לשמש ולכלוך סביבתי)", "ניקוי עמוק והגנה על עור הפנים", .25, 6.2, 1.3, 0.8, .20, "אורח חיים ספורטיבי"),
    ("חובבת פרימיום ופינוק (אנטי-אייג'ינג מתקדם)", "טיפולים טכנולוגיים וסדרות יוקרה", .15, 12.0, 2.2, 2.0, .40, "פרימיום ופינוק"),
    ("טיפוח טבעי (רגישות לחומרים כימיים)", "טיפולים אורגניים והרגעת העור", .25, 7.5, 1.4, 1.0, .25, "טיפוח טבעי"),
]
NAMES = ["מיכל","שירה","דנה","רוני","נועה","מאיה","תמר","יעל","טליה","אביגיל","ליאור","הילה","שני","עדי","גל",
         "מור","ענבל","קרן","אורית","סיון","לימור","רותם","נטע","אפרת","מירב","שרון","ליאת","אלה","אגם","יסמין",
         "ריטה","אולגה","אנה","מרים","נור","ראניה","חן","דקלה","ספיר","עינב"]

def make_clients() -> pd.DataFrame:
    random.seed(42)
    def clip(x, lo, hi):
        return round(min(max(x, lo), hi), 1)

    originals = [("מיכל", 0, 8.5, 1.2), ("שירה", 1, 6.2, 0.8), ("דנה", 2, 12.0, 2.0), ("רוני", 3, 7.5, 1.0)]
    rows = list(originals)
    for _ in range(N - len(originals)):
        i = random.choices(range(4), weights=[s[2] for s in SEGMENTS])[0]
        s = SEGMENTS[i]
        z = random.gauss(0, 1)  # shared factor: spend and visits move together
        spend = clip(s[3] + s[4] * z, 2.0, 20.0)
        freq = clip(s[5] + s[6] * (0.6 * z + 0.8 * random.gauss(0, 1)), 0.2, 4.0)
        rows.append((random.choice(NAMES), i, spend, freq))

    def nbo(category):
        if "יוקרה" in category:    return "חבילת מזותרפיה וסרום זהב 24K", 950
        if "אקספרס" in category:   return "טיפול פוטותרפיה מהיר ומארז אמפולות שבועי", 650
        if "אורגניים" in category: return "פילינג אנזימטי טבעי ומסיכת הזנה עמוקה", 700
        return "טיפול לחות עמוק משולב הגנת UV אקטיבית", 600

    records = []
    for n, (name, i, spend, freq) in enumerate(rows, 1):
        s = SEGMENTS[i]
        offer, price = nbo(s[1])
        records.append({
            "client_id": f"C{n:05d}", "name": name, "monthly_spend": spend, "visit_frequency": freq,
            "lifestyle": s[0], "preferred_category": s[1],
            "ltv_score": round(spend * freq * 1000), "nbo_offer": offer, "price": price,
            "message": f"בהתאם לסגנון החיים שלך ({s[7]}), מומלץ לשלב היום {offer}.",
        })
    return pd.DataFrame(records)


clients_enriched = [
    {
        "name": "מיכל",
        "monthly_spend": 8.5,
        "visit_frequency": 1.2,
        "lifestyle": "קריירה עמוסה (צריכה פתרונות מהירים ואפקטיביים)",
        "preferred_category": "טיפול אקספרס ומוצרי טיפוח ביתיים"
    },
    {
        "name": "שירה",
        "monthly_spend": 6.2,
        "visit_frequency": 0.8,
        "lifestyle": "ספורטיבית (נחשפת הרבה לשמש ולכלוך סביבתי)",
        "preferred_category": "ניקוי עמוק והגנה על עור הפנים"
    },
    {
        "name": "דנה",
        "monthly_spend": 12.0,
        "visit_frequency": 2.0,
        "lifestyle": "חובבת פרימיום ופינוק (אנטי-אייג'ינג מתקדם)",
        "preferred_category": "טיפולים טכנולוגיים וסדרות יוקרה"
    },
    {
        "name": "רוני",
        "monthly_spend": 7.5,
        "visit_frequency": 1.0,
        "lifestyle": "טיפוח טבעי (רגישות לחומרים כימיים)",
        "preferred_category": "טיפולים אורגניים והרגעת העור"
    }
]


@st.cache_resource
def train_model():
    # 1. יצירת סט נתונים סינתטי לאימון מודל ה-LightGBM
    # נדמה 100 לקוחות קודמים כדי לאמן את המודל לזהות חוקיות
    np.random.seed(42)
    n_samples = 100

    # מאפיינים: הוצאה חודשית (במאות שקלים) ותדירות ביקורים
    spend_data = np.random.uniform(5.0, 15.0, n_samples)
    frequency_data = np.random.uniform(0.5, 2.5, n_samples)

    # הגדרת חוקיות לקביעת קטגוריית טיפול מועדפת (Label)
    target_categories = []
    for s, f in zip(spend_data, frequency_data):
        if s >= 10.0 and f >= 1.5:
            target_categories.append("טיפולים טכנולוגיים וסדרות יוקרה")
        elif s < 8.0 and f < 1.0:
            target_categories.append("ניקוי עמוק והגנה על עור הפנים")
        elif s >= 8.0 and f < 1.5:
            target_categories.append("טיפול אקספרס ומוצרי טיפוח ביתיים")
        else:
            target_categories.append("טיפולים אורגניים והרגעת העור")

    # הכנת נתוני האימון
    X_train = pd.DataFrame({
        "monthly_spend": spend_data,
        "visit_frequency": frequency_data
    })

    classes, y_train = np.unique(target_categories, return_inverse=True)

    # 2. בניית ואימון מודל LightGBM Multiclass Classifier
    train_data = lgb.Dataset(X_train, label=y_train)
    params = {
        "objective": "multiclass",
        "num_class": len(classes),
        "metric": "multi_logloss",
        "boosting_type": "gbdt",
        "learning_rate": 0.1,
        "num_leaves": 15,
        "verbose": -1
    }

    # אימון מהיר של המודל
    gbm = lgb.train(params, train_data, num_boost_round=50)
    return gbm, classes

def offers_for(category):
    return OFFERS[next((k for k in OFFERS if k in category), "ניקוי")]


def recommend(df, categories):
    """Add the three offers and their prices according to the given categories."""
    out = df.copy()
    for i, label in enumerate(LABELS):
        out[label] = [offers_for(c)[i][0] for c in categories]
        out[f"price_{label}"] = [offers_for(c)[i][1] for c in categories]
    return out


def predict_categories(df):
    gbm, classes = train_model()
    probs = gbm.predict(df[["monthly_spend", "visit_frequency"]])
    return classes[np.argmax(probs, axis=1)]


def mock_predict(features):
    score = sum(features)
    return (1 if score > 1.0 else 0), min(max(score / 5.0, 0.0), 1.0)


@st.cache_data
def load_all():
    df = make_clients()
    df["predicted_category"] = predict_categories(df)
    return recommend(df, df["predicted_category"])


st.title("💆 מערכת המלצות לקוסמטיקאית: LTV + NBO + Lifestyle")
st.warning("נתוני הדגמה סינתטיים. הסכומים אינם תחזית הכנסות.")

today = pd.DataFrame(clients_enriched)
full = load_all()
tab_today, tab_top3, tab_all, tab_money = st.tabs(["לקוחות היום", "3 המלצות", "5,000 לקוחות", "פוטנציאל הכנסות"])

with tab_today:
    st.subheader("דוח יומי")
    total = 0
    for c in clients_enriched:
        prediction, probability = mock_predict([c["monthly_spend"], c["visit_frequency"]])
        offer, price = offers_for(c["preferred_category"])[0]
        ltv = c["monthly_spend"] * c["visit_frequency"] * 1000
        total += price * prediction
        with st.expander(f"{c['name']} · ציון LTV {ltv:,.0f}"):
            st.write(c["lifestyle"])
            st.write(f"**הצעה (NBO):** {offer}, {price} ש\"ח")
            st.write(f"**סיכוי לפי מודל הדמו:** {probability:.0%}")
    st.metric("פוטנציאל הכנסה נוספת להיום (ש\"ח)", f"{total:,.0f}")
    st.caption("מודל הדמו מסכם את שני המאפיינים, ולכן נותן 100% לכל הלקוחות. הוא אינו חיזוי אמיתי.")

    st.subheader("LTV מול מחיר ההצעה")
    chart = today.assign(
        ltv=today["monthly_spend"] * today["visit_frequency"] * 1000,
        price=[offers_for(c)[0][1] for c in today["preferred_category"]],
        style=today["lifestyle"].str.split(" (", regex=False).str[0],
    )
    st.scatter_chart(chart, x="ltv", y="price", color="style", size=200, x_label="ציון LTV", y_label="מחיר (ש\"ח)")

with tab_top3:
    predicted = predict_categories(today)
    top3 = recommend(today, predicted).assign(category=predicted)
    st.subheader("תחזית LightGBM והמלצות")
    st.dataframe(top3[["name", "category", *LABELS]].rename(columns={"name": "לקוחה", "category": "קטגוריה שנחזתה"}),
                 hide_index=True)

with tab_all:
    counts = full["predicted_category"].value_counts()
    st.subheader("התפלגות הקטגוריות שנחזו")
    st.bar_chart(counts, horizontal=True)
    st.dataframe(pd.DataFrame({"לקוחות": counts, "אחוז": (counts / len(full) * 100).round(2)}))
    match = (full["predicted_category"] == full["preferred_category"]).mean()
    st.metric("התאמה בין תחזית המודל לקטגוריה הרשומה", f"{match:.0%}")
    search = st.text_input("חיפוש לפי שם או מזהה")
    view = full
    if search:
        view = full[full["name"].str.contains(search, regex=False) | full["client_id"].str.contains(search, case=False, regex=False)]
    columns = ["client_id", "name", "monthly_spend", "visit_frequency", "predicted_category", *LABELS]
    st.dataframe(view[columns], hide_index=True)
    st.download_button("הורדה (CSV)", view[columns].to_csv(index=False).encode("utf-8-sig"), "recommendations.csv", "text/csv")

with tab_money:
    rate = st.slider("שיעור המרה (%)", 0, 50, 15) / 100
    sums = pd.Series({label: full[f"price_{label}"].sum() for label in LABELS})
    st.dataframe(pd.DataFrame({"פוטנציאל מלא (ש\"ח)": sums, f"לפי {rate:.0%} המרה (ש\"ח)": (sums * rate).round()}))
    a, b = st.columns(2)
    a.metric("סך הפוטנציאל (ש\"ח)", f"{sums.sum():,.0f}")
    b.metric(f"לפי {rate:.0%} המרה (ש\"ח)", f"{sums.sum() * rate:,.0f}")
