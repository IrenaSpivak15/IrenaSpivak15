import pandas as pd
import streamlit as st

LABEL = {"baladi": "Baladi (online)", "carrefour": "Carrefour", "osher-ad": "Osher Ad",
         "rami-levy": "Rami Levy", "shufersal": "Shufersal Deal", "yochananof": "Yochananof"}

st.set_page_config(page_title="השוואת סל קניות בירושלים", page_icon="🛒", layout="wide")
st.markdown("<style>.stApp h1,.stApp h2,.stApp h3,.stApp p,.stApp label{direction:rtl;text-align:right}</style>",
            unsafe_allow_html=True)


@st.cache_data
def load():
    df = pd.read_csv("basket_clean.csv", dtype={"item_code": str}).set_index("item_code")
    return df["item_name"], df[list(LABEL)]


try:
    names, table = load()
except FileNotFoundError:
    st.error("הקובץ basket_clean.csv חסר. יש להריץ קודם את המחברת.")
    st.stop()

st.title("🛒 איפה הסל שלך זול יותר?")
st.caption("מחירים אחרי מבצעים, 13.12.2026, סניף אחד לכל רשת. חלק מהמבצעים דורשים קניית כמה יחידות.")
shopper, manager = st.tabs(["הסל שלי", "סימולטור לרשת"])

with shopper:
    picked = st.multiselect("בחירת מוצרים", table.index, format_func=lambda c: f"{names[c]} ({c})")
    if picked:
        totals = table.loc[picked].sum().sort_values()
        a, b = st.columns(2)
        a.metric("הרשת הזולה ביותר לסל", LABEL[totals.index[0]], f"{totals.iloc[0]:,.2f} ₪", delta_color="off")
        b.metric("חיסכון מול היקרה ביותר", f"{totals.iloc[-1] - totals.iloc[0]:,.2f} ₪")
        st.bar_chart(totals.rename(index=LABEL), horizontal=True, x_label="₪", y_label="")
        st.dataframe(table.loc[picked].rename(index=names, columns=LABEL).style.format("{:.2f}"))
    else:
        st.info("יש לבחור לפחות מוצר אחד.")

with manager:
    chain = st.selectbox("רשת", list(LABEL), format_func=LABEL.get)
    k = st.slider("בכמה מוצרים להשוות למתחרה הזול ביותר", 0, 300, 20)
    rival = table.drop(columns=chain).min(axis=1)
    gap = (table[chain] - rival).clip(lower=0).nlargest(k)
    new = table.sum()
    new[chain] -= gap.sum()
    a, b, c = st.columns(3)
    a.metric("עלות הסל החדשה", f"{new[chain]:,.0f} ₪", f"{-gap.sum():,.0f} ₪", delta_color="inverse")
    b.metric("דירוג לפני", int(table.sum().rank()[chain]))
    c.metric("דירוג אחרי", int(new.rank()[chain]))
    st.dataframe(pd.DataFrame({"מוצר": names[gap.index], "מחיר נוכחי": table.loc[gap.index, chain],
                               "מתחרה זול ביותר": rival[gap.index], "פער": gap}).round(2), hide_index=True)
