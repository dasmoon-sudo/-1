import streamlit as st
from decimal import Decimal, InvalidOperation

st.set_page_config(page_title="MoS & Intrinsic Value App", page_icon="💹", layout="centered")

st.title("💹 Margin of Safety & Intrinsic Value (DCF)")
st.caption("간단한 웹앱으로 MoS, 목표 매수가, DCF 기반 내재가치를 계산하세요.")

# ---------- Helpers ----------
def to_decimal(x):
    if x in ("", None):
        return None
    try:
        return Decimal(str(x).replace(",", ""))
    except (InvalidOperation, ValueError):
        return None

def mos_percent(intrinsic, price):
    if intrinsic is None or price is None or intrinsic <= 0:
        return None
    return (intrinsic - price) / intrinsic * Decimal(100)

def target_price(intrinsic, mos_target_percent):
    if intrinsic is None or mos_target_percent is None:
        return None
    if not (Decimal(0) <= mos_target_percent < Decimal(100)):
        return None
    return intrinsic * (Decimal(1) - mos_target_percent / Decimal(100))

def dcf_intrinsic_value_per_share(fcf1, years, g, r, tg, net_debt, shares):
    if None in (fcf1, years, g, r, tg, net_debt, shares):
        return None, None, None, None, None
    if shares <= 0 or years <= 0:
        return None, None, None, None, None
    g = g / Decimal(100)
    r = r / Decimal(100)
    tg = tg / Decimal(100)
    if r <= 0 or r <= tg:
        st.warning("⚠️ 할인율(r)은 0보다 크고, 터미널 성장률(tg)보다 커야 합니다.")
    # Project FCFs
    fcf_list = []
    current_fcf = fcf1
    for t in range(1, int(years) + 1):
        if t > 1:
            current_fcf = current_fcf * (Decimal(1) + g)
        fcf_list.append(current_fcf)
    # PV of projected FCFs
    pv_fcf = Decimal(0)
    for t, f in enumerate(fcf_list, start=1):
        pv_fcf += f / ((Decimal(1) + r) ** t)
    # Terminal value (Gordon Growth)
    fcf_yp1 = fcf_list[-1] * (Decimal(1) + g)
    if r - tg <= 0:
        tv = None
        pv_tv = None
    else:
        tv = fcf_yp1 / (r - tg)
        pv_tv = tv / ((Decimal(1) + r) ** int(years))
    if tv is None or pv_tv is None:
        return None, None, None, None, None
    ev = pv_fcf + pv_tv
    equity_value = ev - net_debt
    iv_per_share = equity_value / shares
    return iv_per_share, pv_fcf, pv_tv, ev, equity_value

# ---------- Tabs ----------
tab1, tab2, tab3 = st.tabs(["MoS 계산", "목표 매수가", "DCF 내재가치"])

with tab1:
    st.subheader("Margin of Safety (%)")
    c1, c2 = st.columns(2)
    intrinsic = to_decimal(c1.text_input("내재가치 per share ($)", "100"))
    price = to_decimal(c2.text_input("현재 주가 ($)", "70"))
    if st.button("계산하기", key="mos"):
        mos = mos_percent(intrinsic, price)
        if mos is None:
            st.error("입력값을 확인하세요.")
        else:
            st.success(f"MoS: **{mos:.2f}%**")
            hint = "GOOD (≥30%)" if mos >= 30 else ("OK (≥20%)" if mos >= 20 else "LOW (<20%)")
            st.info(f"Signal: **{hint}**")

with tab2:
    st.subheader("목표 매수가 (Target Buy Price)")
    c3, c4 = st.columns(2)
    intrinsic2 = to_decimal(c3.text_input("내재가치 per share ($)", "120"))
    mos_target = to_decimal(c4.text_input("목표 MoS (%)", "30"))
    if st.button("계산하기", key="target"):
        tp = target_price(intrinsic2, mos_target)
        if tp is None:
            st.error("입력값을 확인하세요.")
        else:
            st.success(f"목표 매수가 ≤ **${tp:,.2f}**")

with tab3:
    st.subheader("DCF 기반 내재가치 (per share)")
    c5, c6 = st.columns(2)
    fcf1 = to_decimal(c5.text_input("내년 FCF (FCF1) $", "10000000"))
    years = to_decimal(c6.text_input("예측 연수 (년)", "10"))
    c7, c8 = st.columns(2)
    g = to_decimal(c7.text_input("연성장률 g (%)", "8"))
    r = to_decimal(c8.text_input("할인율 r (%)", "10"))
    c9, c10 = st.columns(2)
    tg = to_decimal(c9.text_input("터미널 성장률 tg (%)", "2"))
    net_debt = to_decimal(c10.text_input("순부채 (Debt - Cash) $", "0"))
    shares = to_decimal(st.text_input("희석 주식수 (shares)", "1000000"))
    if st.button("DCF 계산하기", key="dcf"):
        iv, pv_fcf, pv_tv, ev, eq = dcf_intrinsic_value_per_share(fcf1, years, g, r, tg, net_debt, shares)
        if iv is None:
            st.error("입력값을 확인하세요 (특히 r > tg, shares > 0).")
        else:
            st.success(f"주당 내재가치: **${iv:,.2f}**")
            with st.expander("상세 계산 결과 열기"):
                st.write(f"PV(FCFs): ${pv_fcf:,.2f}")
                st.write(f"PV(Terminal): ${pv_tv:,.2f}")
                st.write(f"Enterprise Value: ${ev:,.2f}")
                st.write(f"Equity Value: ${eq:,.2f}")
            # Optional: MoS quick check
            price_now = to_decimal(st.text_input("현재 주가 입력(선택) $", ""))
            if price_now:
                mos_now = mos_percent(iv, price_now)
                if mos_now is not None:
                    st.info(f"현재가 기준 MoS: **{mos_now:.2f}%**")

st.divider()
st.caption("ⓘ 교육용 앱입니다. 가정/입력값에 따른 결과 차이가 클 수 있으며, 실제 투자 전 반드시 별도의 검증이 필요합니다.")
