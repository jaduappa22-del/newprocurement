"""
PROCURE-X : 구매 프로세스 통합 관리 시스템 (Streamlit)
구매요청(PR) → 승인 → 발주(PO) → 입고/검수(GR) → 이력/리포트
실행:  streamlit run app.py
"""
import sqlite3
import datetime as dt

import pandas as pd
import plotly.express as px
import streamlit as st

# ─────────────────────────────────────────────────────────────
# 기본 설정
# ─────────────────────────────────────────────────────────────
st.set_page_config(page_title="PROCURE-X | 구매관리", page_icon="🏢", layout="wide")
DB_PATH = "procure.db"
TODAY = dt.date.today()

NAVY, BLUE, GOLD = "#0B1F3A", "#1F6FEB", "#F5B301"

STATUS_ICON = {
    "요청": "🟡 요청", "승인": "🟢 승인", "반려": "🔴 반려", "발주완료": "🔵 발주완료",
    "발주": "🔵 발주", "부분입고": "🟠 부분입고", "입고완료": "✅ 입고완료",
    "합격": "✅ 합격", "부분합격": "🟠 부분합격", "불합격": "🔴 불합격",
}

# 역할별 권한
ROLES = {
    "요청자":   ["대시보드", "구매요청", "이력조회"],
    "승인자":   ["대시보드", "승인관리", "이력조회"],
    "구매담당": ["대시보드", "구매요청", "승인관리", "발주관리", "이력조회", "기준정보"],
    "검수담당": ["대시보드", "입고검수", "이력조회"],
    "관리자":   ["대시보드", "구매요청", "승인관리", "발주관리", "입고검수", "이력조회", "기준정보"],
}
MENU_ICON = {
    "대시보드": "📊", "구매요청": "📝", "승인관리": "✔️", "발주관리": "📦",
    "입고검수": "🔍", "이력조회": "🗂️", "기준정보": "⚙️",
}

# ─────────────────────────────────────────────────────────────
# 스타일 (ERP 느낌 CSS)
# ─────────────────────────────────────────────────────────────
st.markdown(
    f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700;900&display=swap');
html, body, [class*="css"] {{ font-family: 'Noto Sans KR', sans-serif; }}
#MainMenu, footer {{ visibility: hidden; }}
.block-container {{ padding-top: 1.2rem; padding-bottom: 2rem; max-width: 1500px; }}
[data-testid="stAppViewContainer"] {{ background: #F1F4F9; }}

/* 사이드바 */
[data-testid="stSidebar"] {{ background: linear-gradient(180deg, {NAVY} 0%, #12305A 100%); }}
[data-testid="stSidebar"] * {{ color: #E8EEF7 !important; }}
[data-testid="stSidebar"] .stRadio label {{
    padding: 9px 12px; border-radius: 8px; margin-bottom: 2px; width: 100%;
}}
[data-testid="stSidebar"] .stRadio label:hover {{ background: rgba(255,255,255,.08); }}
[data-testid="stSidebar"] hr {{ border-color: rgba(255,255,255,.15); }}
[data-testid="stSidebar"] input, [data-testid="stSidebar"] [data-baseweb="select"] * {{ color: #0B1F3A !important; }}
.brand {{ font-size: 22px; font-weight: 900; letter-spacing: 1px; }}
.brand span {{ color: {GOLD}; }}
.brand-sub {{ font-size: 11px; opacity: .6; margin-top: -4px; letter-spacing: 2px; }}

/* 페이지 헤더 */
.page-head {{
    background: #fff; border-radius: 14px; padding: 18px 24px; margin-bottom: 18px;
    box-shadow: 0 2px 10px rgba(11,31,58,.06); display: flex; justify-content: space-between;
    align-items: center; border-left: 6px solid {BLUE};
}}
.page-head h2 {{ margin: 0; font-size: 22px; color: {NAVY}; font-weight: 900; }}
.page-head p {{ margin: 2px 0 0 0; font-size: 13px; color: #6B7A90; }}
.crumb {{ font-size: 12px; color: #8A97AB; }}

/* KPI 카드 */
.kpi {{
    background: #fff; border-radius: 14px; padding: 18px 20px;
    box-shadow: 0 2px 10px rgba(11,31,58,.06); position: relative; overflow: hidden;
}}
.kpi .lbl {{ font-size: 12px; color: #6B7A90; font-weight: 500; }}
.kpi .val {{ font-size: 28px; font-weight: 900; color: {NAVY}; margin-top: 4px; }}
.kpi .sub {{ font-size: 12px; color: #8A97AB; margin-top: 2px; }}
.kpi .ico {{
    position: absolute; right: 16px; top: 14px; font-size: 30px; opacity: .15;
}}
.kpi.b1 {{ border-top: 4px solid {BLUE}; }}
.kpi.b2 {{ border-top: 4px solid {GOLD}; }}
.kpi.b3 {{ border-top: 4px solid #12B886; }}
.kpi.b4 {{ border-top: 4px solid #F76707; }}
.kpi.b5 {{ border-top: 4px solid #7048E8; }}

/* 섹션 카드 */
.card-title {{
    font-size: 15px; font-weight: 700; color: {NAVY}; margin: 6px 0 10px 0;
}}
div[data-testid="stForm"] {{
    background: #fff; border-radius: 14px; border: none;
    box-shadow: 0 2px 10px rgba(11,31,58,.06); padding: 22px;
}}
.stButton > button, .stFormSubmitButton > button {{
    background: {BLUE}; color: #fff; border: none; border-radius: 8px;
    font-weight: 700; padding: 8px 22px;
}}
.stButton > button:hover, .stFormSubmitButton > button:hover {{ background: #1558BF; color: #fff; }}
[data-testid="stDataFrame"] {{ border-radius: 12px; overflow: hidden;
    box-shadow: 0 2px 10px rgba(11,31,58,.06); }}

/* 프로세스 스텝 */
.steps {{ display: flex; gap: 8px; margin-bottom: 18px; }}
.step {{
    flex: 1; background: #fff; border-radius: 10px; padding: 10px 12px; text-align: center;
    font-size: 13px; font-weight: 700; color: #8A97AB;
    box-shadow: 0 1px 6px rgba(11,31,58,.05);
}}
.step.on {{ background: {NAVY}; color: #fff; }}
</style>
""",
    unsafe_allow_html=True,
)

# ─────────────────────────────────────────────────────────────
# DB 유틸
# ─────────────────────────────────────────────────────────────
def conn():
    c = sqlite3.connect(DB_PATH, check_same_thread=False)
    return c


def q(sql, params=()):
    with conn() as c:
        return pd.read_sql_query(sql, c, params=params)


def run(sql, params=()):
    with conn() as c:
        c.execute(sql, params)
        c.commit()


def init_db():
    with conn() as c:
        c.executescript(
            """
        CREATE TABLE IF NOT EXISTS vendors(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE, manager TEXT, phone TEXT, email TEXT);
        CREATE TABLE IF NOT EXISTS items(
            code TEXT PRIMARY KEY, name TEXT, unit TEXT, price REAL, vendor TEXT);
        CREATE TABLE IF NOT EXISTS pr(
            pr_no TEXT PRIMARY KEY, req_date TEXT, requester TEXT, dept TEXT,
            item_code TEXT, item_name TEXT, qty REAL, unit TEXT, est_price REAL,
            need_date TEXT, reason TEXT, status TEXT, approver TEXT, appr_date TEXT, appr_note TEXT);
        CREATE TABLE IF NOT EXISTS po(
            po_no TEXT PRIMARY KEY, pr_no TEXT, po_date TEXT, vendor TEXT,
            item_code TEXT, item_name TEXT, qty REAL, unit TEXT, unit_price REAL,
            amount REAL, delivery_date TEXT, status TEXT, buyer TEXT);
        CREATE TABLE IF NOT EXISTS gr(
            id INTEGER PRIMARY KEY AUTOINCREMENT, po_no TEXT, gr_date TEXT,
            recv_qty REAL, pass_qty REAL, fail_qty REAL, inspector TEXT, result TEXT, note TEXT);
        """
        )
        if c.execute("SELECT COUNT(*) FROM vendors").fetchone()[0] == 0:
            c.executemany(
                "INSERT INTO vendors(name,manager,phone,email) VALUES(?,?,?,?)",
                [
                    ("대한전자부품", "김영수", "02-1234-5678", "kim@daehan.co.kr"),
                    ("한빛산업", "이지은", "031-222-3333", "lee@hanbit.co.kr"),
                    ("스마트오피스", "박민준", "02-777-8888", "park@smartoffice.kr"),
                    ("글로벌패키징", "최서연", "032-555-1212", "choi@gpack.co.kr"),
                ],
            )
            c.executemany(
                "INSERT INTO items VALUES(?,?,?,?,?)",
                [
                    ("ITM-001", "PCB 기판 (4Layer)", "EA", 3200, "대한전자부품"),
                    ("ITM-002", "커넥터 케이블 A형", "EA", 850, "대한전자부품"),
                    ("ITM-003", "산업용 윤활유 20L", "CAN", 78000, "한빛산업"),
                    ("ITM-004", "안전장갑 (L)", "BOX", 12500, "한빛산업"),
                    ("ITM-005", "A4 복사용지 (박스)", "BOX", 24000, "스마트오피스"),
                    ("ITM-006", "골판지 박스 5호", "EA", 650, "글로벌패키징"),
                ],
            )
            # 데모 데이터
            demo_pr = [
                ("PR-20260901-001", "2026-09-01", "홍길동", "생산1팀", "ITM-001", "PCB 기판 (4Layer)", 2000, "EA", 3200, "2026-09-20", "신규 라인 증설", "발주완료"),
                ("PR-20260905-001", "2026-09-05", "김민지", "총무팀", "ITM-005", "A4 복사용지 (박스)", 50, "BOX", 24000, "2026-09-15", "분기 소모품", "발주완료"),
                ("PR-20260915-001", "2026-09-15", "이철수", "생산2팀", "ITM-003", "산업용 윤활유 20L", 10, "CAN", 78000, "2026-10-05", "정기 정비", "발주완료"),
                ("PR-20261020-001", "2026-10-20", "박지훈", "물류팀", "ITM-006", "골판지 박스 5호", 5000, "EA", 650, "2026-11-05", "출하 포장재", "승인"),
                ("PR-20261105-001", "2026-11-05", "홍길동", "생산1팀", "ITM-002", "커넥터 케이블 A형", 3000, "EA", 850, "2026-11-30", "재고 보충", "요청"),
                ("PR-20261120-001", "2026-11-20", "김민지", "총무팀", "ITM-004", "안전장갑 (L)", 40, "BOX", 12500, "2026-12-05", "안전용품 교체", "요청"),
            ]
            for r in demo_pr:
                c.execute(
                    "INSERT INTO pr(pr_no,req_date,requester,dept,item_code,item_name,qty,unit,est_price,need_date,reason,status,approver,appr_date,appr_note) "
                    "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (*r, "박부장" if r[-1] != "요청" else None, r[1] if r[-1] != "요청" else None, ""),
                )
            demo_po = [
                ("PO-20260903-001", "PR-20260901-001", "2026-09-03", "대한전자부품", "ITM-001", "PCB 기판 (4Layer)", 2000, "EA", 3200, "2026-09-20", "입고완료"),
                ("PO-20260907-001", "PR-20260905-001", "2026-09-07", "스마트오피스", "ITM-005", "A4 복사용지 (박스)", 50, "BOX", 24000, "2026-09-15", "입고완료"),
                ("PO-20260917-001", "PR-20260915-001", "2026-09-17", "한빛산업", "ITM-003", "산업용 윤활유 20L", 10, "CAN", 78000, "2026-10-05", "부분입고"),
            ]
            for r in demo_po:
                c.execute(
                    "INSERT INTO po VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (*r[:9], r[6] * r[8], r[9], r[10], "구매팀 정대리"),
                )
            demo_gr = [
                ("PO-20260903-001", "2026-09-19", 2000, 1980, 20, "검수 최과장", "부분합격", "납땜 불량 20EA 반품"),
                ("PO-20260903-001", "2026-09-25", 20, 20, 0, "검수 최과장", "합격", "재납품 확인"),
                ("PO-20260907-001", "2026-09-14", 50, 50, 0, "검수 최과장", "합격", ""),
                ("PO-20260917-001", "2026-10-04", 6, 6, 0, "검수 최과장", "합격", "잔량 추후 입고"),
            ]
            c.executemany(
                "INSERT INTO gr(po_no,gr_date,recv_qty,pass_qty,fail_qty,inspector,result,note) VALUES(?,?,?,?,?,?,?,?)",
                demo_gr,
            )
        c.commit()


def next_no(prefix, table, col):
    d = TODAY.strftime("%Y%m%d")
    n = q(f"SELECT COUNT(*) AS n FROM {table} WHERE {col} LIKE ?", (f"{prefix}-{d}-%",))["n"][0]
    return f"{prefix}-{d}-{n + 1:03d}"


def won(v):
    return f"₩{v:,.0f}"


def flash(msg):
    st.session_state["flash"] = msg


def show_flash():
    if "flash" in st.session_state:
        st.toast(st.session_state.pop("flash"), icon="✅")


def style_status(df, cols=("status", "result")):
    d = df.copy()
    for c in cols:
        if c in d.columns:
            d[c] = d[c].map(lambda x: STATUS_ICON.get(x, x))
    return d


def header(title, desc, step=None):
    st.markdown(
        f"""<div class="page-head"><div>
        <div class="crumb">PROCURE-X &nbsp;›&nbsp; {title}</div>
        <h2>{MENU_ICON.get(title,'')} {title}</h2><p>{desc}</p></div>
        <div style="text-align:right;font-size:12px;color:#8A97AB">{TODAY.strftime('%Y년 %m월 %d일')}<br>
        <b style="color:{NAVY}">{st.session_state.get('user','')}</b> · {st.session_state.get('role','')}</div></div>""",
        unsafe_allow_html=True,
    )
    if step is not None:
        names = ["① 구매요청", "② 승인", "③ 발주", "④ 입고·검수", "⑤ 완료"]
        html = "".join(f'<div class="step {"on" if i == step else ""}">{n}</div>' for i, n in enumerate(names))
        st.markdown(f'<div class="steps">{html}</div>', unsafe_allow_html=True)


def kpi(col, cls, label, value, sub, icon):
    col.markdown(
        f'<div class="kpi {cls}"><div class="ico">{icon}</div><div class="lbl">{label}</div>'
        f'<div class="val">{value}</div><div class="sub">{sub}</div></div>',
        unsafe_allow_html=True,
    )


# ─────────────────────────────────────────────────────────────
# 페이지: 대시보드
# ─────────────────────────────────────────────────────────────
def page_dashboard():
    header("대시보드", "구매 프로세스 현황을 한눈에 확인합니다.")
    pr, po, gr = q("SELECT * FROM pr"), q("SELECT * FROM po"), q("SELECT * FROM gr")

    wait = int((pr["status"] == "요청").sum())
    ready = int((pr["status"] == "승인").sum())
    open_po = int((po["status"] != "입고완료").sum())
    total_amt = po["amount"].sum() if len(po) else 0
    rate = (gr["pass_qty"].sum() / gr["recv_qty"].sum() * 100) if len(gr) and gr["recv_qty"].sum() else 0

    c = st.columns(5)
    kpi(c[0], "b1", "전체 구매요청", f"{len(pr)}건", "누적", "📝")
    kpi(c[1], "b2", "승인 대기", f"{wait}건", f"발주 대기 {ready}건", "⏳")
    kpi(c[2], "b4", "진행 중 발주", f"{open_po}건", "입고 미완료", "📦")
    kpi(c[3], "b5", "누적 발주금액", won(total_amt), "VAT 별도", "💰")
    kpi(c[4], "b3", "검수 합격률", f"{rate:.1f}%", "수량 기준", "✅")
    st.write("")

    l, r = st.columns([3, 2])
    with l:
        st.markdown('<div class="card-title">📈 월별 발주금액</div>', unsafe_allow_html=True)
        if len(po):
            m = po.assign(월=po["po_date"].str[:7]).groupby("월", as_index=False)["amount"].sum()
            fig = px.bar(m, x="월", y="amount", text_auto=".2s", color_discrete_sequence=[BLUE])
            fig.update_layout(height=320, margin=dict(l=0, r=0, t=10, b=0), plot_bgcolor="white",
                              paper_bgcolor="white", yaxis_title=None, xaxis_title=None)
            st.plotly_chart(fig)
    with r:
        st.markdown('<div class="card-title">🏭 거래처별 발주 비중</div>', unsafe_allow_html=True)
        if len(po):
            v = po.groupby("vendor", as_index=False)["amount"].sum()
            fig = px.pie(v, names="vendor", values="amount", hole=0.55,
                         color_discrete_sequence=[NAVY, BLUE, GOLD, "#12B886", "#7048E8"])
            fig.update_layout(height=320, margin=dict(l=0, r=0, t=10, b=0), paper_bgcolor="white")
            st.plotly_chart(fig)

    a, b = st.columns(2)
    with a:
        st.markdown('<div class="card-title">🔔 처리 필요: 승인 대기 요청</div>', unsafe_allow_html=True)
        t = pr[pr["status"] == "요청"][["pr_no", "requester", "item_name", "qty", "need_date"]]
        st.dataframe(t, hide_index=True,
                     column_config={"pr_no": "요청번호", "requester": "요청자", "item_name": "품목",
                                    "qty": "수량", "need_date": "필요일"})
    with b:
        st.markdown('<div class="card-title">🚚 진행 중 발주 (입고 대기)</div>', unsafe_allow_html=True)
        t = style_status(po[po["status"] != "입고완료"])[["po_no", "vendor", "item_name", "qty", "delivery_date", "status"]]
        st.dataframe(t, hide_index=True,
                     column_config={"po_no": "발주번호", "vendor": "거래처", "item_name": "품목",
                                    "qty": "수량", "delivery_date": "납기일", "status": "상태"})


# ─────────────────────────────────────────────────────────────
# 페이지: 구매요청
# ─────────────────────────────────────────────────────────────
def page_pr():
    header("구매요청", "필요한 품목을 등록하면 승인 절차로 전달됩니다.", step=0)
    items = q("SELECT * FROM items ORDER BY code")
    with st.form("pr_form", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        requester = c1.text_input("요청자", value=st.session_state.get("user", ""))
        dept = c2.selectbox("요청부서", ["생산1팀", "생산2팀", "물류팀", "총무팀", "품질팀", "연구소"])
        need = c3.date_input("필요일", value=TODAY + dt.timedelta(days=14), min_value=TODAY)
        c4, c5, c6 = st.columns([2, 1, 1])
        label = c4.selectbox("품목", items["code"] + " | " + items["name"])
        qty = c5.number_input("수량", min_value=1, value=1, step=1)
        reason = c6.text_input("요청사유")
        ok = st.form_submit_button("📨 구매요청 등록")

    if ok:
        code = label.split(" | ")[0]
        it = items[items["code"] == code].iloc[0]
        no = next_no("PR", "pr", "pr_no")
        run("INSERT INTO pr(pr_no,req_date,requester,dept,item_code,item_name,qty,unit,est_price,need_date,reason,status) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (no, str(TODAY), requester, dept, code, it["name"], qty, it["unit"], it["price"], str(need), reason, "요청"))
        flash(f"구매요청 {no} 등록 완료")
        st.rerun()

    st.markdown('<div class="card-title">내 구매요청 현황</div>', unsafe_allow_html=True)
    df = q("SELECT pr_no,req_date,requester,dept,item_name,qty,unit,est_price,need_date,status FROM pr ORDER BY pr_no DESC")
    st.dataframe(style_status(df), hide_index=True,
                 column_config={"pr_no": "요청번호", "req_date": "요청일", "requester": "요청자", "dept": "부서",
                                "item_name": "품목", "qty": "수량", "unit": "단위",
                                "est_price": st.column_config.NumberColumn("예상단가", format="₩%d"),
                                "need_date": "필요일", "status": "상태"})


# ─────────────────────────────────────────────────────────────
# 페이지: 승인관리
# ─────────────────────────────────────────────────────────────
def page_approval():
    header("승인관리", "구매요청을 검토하고 승인 또는 반려합니다.", step=1)
    df = q("SELECT * FROM pr WHERE status='요청' ORDER BY pr_no")
    if df.empty:
        st.success("승인 대기 중인 요청이 없습니다. 🎉")
        return
    df["예상금액"] = df["qty"] * df["est_price"]
    st.dataframe(df[["pr_no", "requester", "dept", "item_name", "qty", "unit", "예상금액", "need_date", "reason"]],
                 hide_index=True,
                 column_config={"pr_no": "요청번호", "requester": "요청자", "dept": "부서", "item_name": "품목",
                                "qty": "수량", "unit": "단위", "예상금액": st.column_config.NumberColumn(format="₩%d"),
                                "need_date": "필요일", "reason": "사유"})
    with st.form("appr"):
        c1, c2 = st.columns([1, 2])
        sel = c1.selectbox("처리할 요청", df["pr_no"])
        note = c2.text_input("승인/반려 의견")
        b1, b2, _ = st.columns([1, 1, 4])
        ap, rj = b1.form_submit_button("✔️ 승인"), b2.form_submit_button("✖️ 반려")
    if ap or rj:
        status = "승인" if ap else "반려"
        run("UPDATE pr SET status=?, approver=?, appr_date=?, appr_note=? WHERE pr_no=?",
            (status, st.session_state["user"], str(TODAY), note, sel))
        flash(f"{sel} {status} 처리되었습니다.")
        st.rerun()


# ─────────────────────────────────────────────────────────────
# 페이지: 발주관리
# ─────────────────────────────────────────────────────────────
def page_po():
    header("발주관리", "승인된 요청을 거래처에 발주합니다.", step=2)
    ready = q("SELECT * FROM pr WHERE status='승인' ORDER BY pr_no")
    vendors = q("SELECT name FROM vendors ORDER BY name")["name"].tolist()
    items = q("SELECT * FROM items").set_index("code")

    st.markdown('<div class="card-title">발주 대기 (승인 완료)</div>', unsafe_allow_html=True)
    if ready.empty:
        st.info("발주 대기 건이 없습니다.")
    else:
        with st.form("po_form"):
            c1, c2, c3 = st.columns(3)
            sel = c1.selectbox("승인된 요청", ready["pr_no"] + " | " + ready["item_name"])
            pr_no = sel.split(" | ")[0]
            row = ready[ready["pr_no"] == pr_no].iloc[0]
            dv = items.loc[row["item_code"], "vendor"]
            vendor = c2.selectbox("거래처", vendors, index=vendors.index(dv) if dv in vendors else 0)
            deliv = c3.date_input("납기일", value=dt.date.fromisoformat(row["need_date"]))
            c4, c5, c6 = st.columns(3)
            qty = c4.number_input("발주수량", min_value=1.0, value=float(row["qty"]))
            price = c5.number_input("발주단가(₩)", min_value=0.0, value=float(row["est_price"]))
            c6.metric("발주금액", won(qty * price))
            ok = st.form_submit_button("📦 발주 확정")
        if ok:
            no = next_no("PO", "po", "po_no")
            run("INSERT INTO po VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (no, pr_no, str(TODAY), vendor, row["item_code"], row["item_name"], qty, row["unit"],
                 price, qty * price, str(deliv), "발주", st.session_state["user"]))
            run("UPDATE pr SET status='발주완료' WHERE pr_no=?", (pr_no,))
            flash(f"발주서 {no} 생성 완료")
            st.rerun()

    st.markdown('<div class="card-title">발주 내역</div>', unsafe_allow_html=True)
    po = q("SELECT po_no,po_date,vendor,item_name,qty,unit,unit_price,amount,delivery_date,status FROM po ORDER BY po_no DESC")
    st.dataframe(style_status(po), hide_index=True,
                 column_config={"po_no": "발주번호", "po_date": "발주일", "vendor": "거래처", "item_name": "품목",
                                "qty": "수량", "unit": "단위",
                                "unit_price": st.column_config.NumberColumn("단가", format="₩%d"),
                                "amount": st.column_config.NumberColumn("금액", format="₩%d"),
                                "delivery_date": "납기일", "status": "상태"})
    st.download_button("⬇️ 발주내역 CSV", po.to_csv(index=False).encode("utf-8-sig"), "po_list.csv", "text/csv")


# ─────────────────────────────────────────────────────────────
# 페이지: 입고검수
# ─────────────────────────────────────────────────────────────
def page_gr():
    header("입고검수", "납품된 물품의 수량과 품질을 검수하고 입고 처리합니다.", step=3)
    po = q("""SELECT p.*, COALESCE((SELECT SUM(pass_qty) FROM gr WHERE gr.po_no=p.po_no),0) AS got
              FROM po p WHERE p.status!='입고완료' ORDER BY po_no""")
    if po.empty:
        st.success("입고 대기 중인 발주가 없습니다. 🎉")
    else:
        po["잔량"] = po["qty"] - po["got"]
        st.markdown('<div class="card-title">입고 대기 발주</div>', unsafe_allow_html=True)
        st.dataframe(style_status(po[["po_no", "vendor", "item_name", "qty", "got", "잔량", "delivery_date", "status"]]),
                     hide_index=True,
                     column_config={"po_no": "발주번호", "vendor": "거래처", "item_name": "품목", "qty": "발주수량",
                                    "got": "합격입고", "delivery_date": "납기일", "status": "상태"})
        with st.form("gr_form", clear_on_submit=True):
            sel = st.selectbox("검수할 발주", po["po_no"] + " | " + po["item_name"])
            po_no = sel.split(" | ")[0]
            row = po[po["po_no"] == po_no].iloc[0]
            c1, c2, c3 = st.columns(3)
            recv = c1.number_input("납품(수령) 수량", min_value=0.0, value=float(row["잔량"]))
            passq = c2.number_input("합격 수량", min_value=0.0, value=float(row["잔량"]))
            failq = c3.number_input("불합격 수량", min_value=0.0, value=0.0)
            c4, c5 = st.columns([1, 2])
            insp = c4.text_input("검수자", value=st.session_state.get("user", ""))
            note = c5.text_input("검수 의견 / 불량 내용")
            ok = st.form_submit_button("🔍 검수 완료 처리")
        if ok:
            if abs(recv - (passq + failq)) > 1e-9:
                st.error("납품수량 = 합격수량 + 불합격수량 이어야 합니다.")
            elif passq > row["잔량"]:
                st.error(f"합격수량이 발주 잔량({row['잔량']:,.0f})을 초과할 수 없습니다.")
            else:
                result = "합격" if failq == 0 else ("불합격" if passq == 0 else "부분합격")
                run("INSERT INTO gr(po_no,gr_date,recv_qty,pass_qty,fail_qty,inspector,result,note) VALUES(?,?,?,?,?,?,?,?)",
                    (po_no, str(TODAY), recv, passq, failq, insp, result, note))
                total = row["got"] + passq
                new = "입고완료" if total >= row["qty"] else ("부분입고" if total > 0 else "발주")
                run("UPDATE po SET status=? WHERE po_no=?", (new, po_no))
                flash(f"{po_no} 검수 {result} → 발주상태 [{new}]")
                st.rerun()

    st.markdown('<div class="card-title">검수 이력</div>', unsafe_allow_html=True)
    g = q("SELECT gr_date,po_no,recv_qty,pass_qty,fail_qty,result,inspector,note FROM gr ORDER BY id DESC")
    st.dataframe(style_status(g), hide_index=True,
                 column_config={"gr_date": "검수일", "po_no": "발주번호", "recv_qty": "납품", "pass_qty": "합격",
                                "fail_qty": "불합격", "result": "결과", "inspector": "검수자", "note": "비고"})


# ─────────────────────────────────────────────────────────────
# 페이지: 이력조회 (통합 추적)
# ─────────────────────────────────────────────────────────────
def page_history():
    header("이력조회", "요청 → 발주 → 입고까지 전 과정을 추적합니다.", step=4)
    df = q("""
        SELECT pr.pr_no, pr.req_date, pr.requester, pr.item_name, pr.qty AS req_qty, pr.status AS pr_status,
               po.po_no, po.vendor, po.amount, po.delivery_date, po.status AS po_status,
               COALESCE((SELECT SUM(pass_qty) FROM gr WHERE gr.po_no=po.po_no),0) AS got
        FROM pr LEFT JOIN po ON pr.pr_no = po.pr_no ORDER BY pr.pr_no DESC""")
    c1, c2, c3 = st.columns(3)
    kw = c1.text_input("🔎 검색 (품목/요청자/거래처/번호)")
    stt = c2.multiselect("요청 상태", ["요청", "승인", "반려", "발주완료"])
    c3.write("")
    if kw:
        mask = df.astype(str).apply(lambda s: s.str.contains(kw, case=False, na=False)).any(axis=1)
        df = df[mask]
    if stt:
        df = df[df["pr_status"].isin(stt)]
    out = df.copy()
    out["pr_status"] = out["pr_status"].map(lambda x: STATUS_ICON.get(x, x))
    out["po_status"] = out["po_status"].map(lambda x: STATUS_ICON.get(x, x) if x else "-")
    st.dataframe(out, hide_index=True,
                 column_config={"pr_no": "요청번호", "req_date": "요청일", "requester": "요청자", "item_name": "품목",
                                "req_qty": "요청수량", "pr_status": "요청상태", "po_no": "발주번호", "vendor": "거래처",
                                "amount": st.column_config.NumberColumn("발주금액", format="₩%d"),
                                "delivery_date": "납기일", "po_status": "발주상태", "got": "입고(합격)"})
    st.download_button("⬇️ 전체이력 CSV", df.to_csv(index=False).encode("utf-8-sig"), "history.csv", "text/csv")


# ─────────────────────────────────────────────────────────────
# 페이지: 기준정보
# ─────────────────────────────────────────────────────────────
def page_master():
    header("기준정보", "거래처와 품목 마스터를 관리합니다.")
    t1, t2 = st.tabs(["🏭 거래처", "📦 품목"])
    with t1:
        with st.form("v_form", clear_on_submit=True):
            c = st.columns(4)
            n, m, p, e = c[0].text_input("거래처명"), c[1].text_input("담당자"), c[2].text_input("연락처"), c[3].text_input("이메일")
            if st.form_submit_button("➕ 거래처 추가") and n:
                try:
                    run("INSERT INTO vendors(name,manager,phone,email) VALUES(?,?,?,?)", (n, m, p, e))
                    flash("거래처 등록 완료"); st.rerun()
                except sqlite3.IntegrityError:
                    st.error("이미 등록된 거래처입니다.")
        st.dataframe(q("SELECT name,manager,phone,email FROM vendors"), hide_index=True,
                     column_config={"name": "거래처명", "manager": "담당자", "phone": "연락처", "email": "이메일"})
    with t2:
        vs = q("SELECT name FROM vendors")["name"].tolist()
        with st.form("i_form", clear_on_submit=True):
            c = st.columns(5)
            code, name, unit = c[0].text_input("품목코드"), c[1].text_input("품목명"), c[2].text_input("단위", value="EA")
            price, ven = c[3].number_input("기준단가", min_value=0.0, step=100.0), c[4].selectbox("주거래처", vs)
            if st.form_submit_button("➕ 품목 추가") and code and name:
                try:
                    run("INSERT INTO items VALUES(?,?,?,?,?)", (code, name, unit, price, ven))
                    flash("품목 등록 완료"); st.rerun()
                except sqlite3.IntegrityError:
                    st.error("이미 존재하는 품목코드입니다.")
        st.dataframe(q("SELECT * FROM items"), hide_index=True,
                     column_config={"code": "코드", "name": "품목명", "unit": "단위",
                                    "price": st.column_config.NumberColumn("기준단가", format="₩%d"), "vendor": "주거래처"})


# ─────────────────────────────────────────────────────────────
# 메인
# ─────────────────────────────────────────────────────────────
PAGES = {
    "대시보드": page_dashboard, "구매요청": page_pr, "승인관리": page_approval, "발주관리": page_po,
    "입고검수": page_gr, "이력조회": page_history, "기준정보": page_master,
}


def main():
    init_db()
    with st.sidebar:
        st.markdown('<div class="brand">PROCURE<span>-X</span></div><div class="brand-sub">SMART PURCHASING ERP</div>',
                    unsafe_allow_html=True)
        st.divider()
        role = st.selectbox("역할 (데모용 전환)", list(ROLES.keys()), index=len(ROLES) - 1)
        user = st.text_input("사용자명", value="홍길동")
        st.session_state["role"], st.session_state["user"] = role, user
        st.divider()
        menu = st.radio("메뉴", ROLES[role], format_func=lambda x: f"{MENU_ICON[x]}  {x}", label_visibility="collapsed")
        st.divider()
        st.caption("© 2026 PROCURE-X · v1.0")
    show_flash()
    PAGES[menu]()


if __name__ == "__main__":
    main()
