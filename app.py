import streamlit as st
import yfinance as yf
import pandas as pd

# -----------------------------------------------------------------------------
# 1. CONFIGURATION & RETIREMENT DATA UNIVERSE
# -----------------------------------------------------------------------------

st.set_page_config(page_title="Retiree Income Planner", page_icon="👴", layout="wide")

# "Yield" is estimated conservatively for the backup data to ensure safety.
ETF_DB = {
    # --- SAFETY BUCKET (Cash Substitutes) ---
    "SGOV": {"Name": "iShares 0-3 Month Treasury", "Type": "Cash-Like", "Yield": 0.051, "Price": 100.50, "Risk": 1},
    "USFR": {"Name": "WisdomTree Floating Rate", "Type": "Cash-Like", "Yield": 0.052, "Price": 50.40, "Risk": 1},
    "BND":  {"Name": "Vanguard Total Bond", "Type": "Bonds", "Yield": 0.032, "Price": 72.50, "Risk": 2},
    
    # --- RELIABLE DIVIDENDS (Growth & Safety) ---
    "SCHD": {"Name": "Schwab U.S. Dividend Equity", "Type": "Div Growth", "Yield": 0.034, "Price": 76.00, "Risk": 4},
    "VYM":  {"Name": "Vanguard High Div Yield", "Type": "Div Value", "Yield": 0.029, "Price": 115.00, "Risk": 4},
    "VIG":  {"Name": "Vanguard Div Appreciation", "Type": "Div Growth", "Yield": 0.019, "Price": 160.00, "Risk": 4},
    "DGRO": {"Name": "iShares Core Div Growth", "Type": "Div Growth", "Yield": 0.024, "Price": 54.00, "Risk": 4},

    # --- INCOME BOOSTERS (Higher Yield / Risk) ---
    "JEPI": {"Name": "JPMorgan Equity Premium", "Type": "High Income", "Yield": 0.075, "Price": 55.00, "Risk": 6},
    "JEPQ": {"Name": "JPMorgan Nasdaq Equity Prem", "Type": "High Income", "Yield": 0.092, "Price": 52.00, "Risk": 7},
    "O":    {"Name": "Realty Income Corp (REIT)", "Type": "Monthly Div", "Yield": 0.055, "Price": 53.00, "Risk": 5},
}

# -----------------------------------------------------------------------------
# 2. DATA FETCHING
# -----------------------------------------------------------------------------

@st.cache_data(ttl=3600)
def get_live_data(tickers):
    """
    Fetches live prices. Uses backup data if Yahoo fails.
    Returns a dictionary of {Ticker: CurrentPrice}
    """
    live_prices = {}
    
    # Attempt Live Fetch
    try:
        data = yf.download(" ".join(tickers), period="1d", group_by='ticker', threads=False, progress=False)
        
        for t in tickers:
            try:
                # Handle single vs multi ticker logic in yfinance
                if len(tickers) > 1:
                    price = data[t]['Close'].iloc[-1]
                else:
                    price = data['Close'].iloc[-1]
                live_prices[t] = float(price)
            except:
                live_prices[t] = ETF_DB[t]["Price"] # Fallback
    except:
        # Global failure fallback
        for t in tickers:
            live_prices[t] = ETF_DB[t]["Price"]
            
    return live_prices

# -----------------------------------------------------------------------------
# 3. HELPER: PORTFOLIO CONSTRUCTION
# -----------------------------------------------------------------------------

def build_portfolio(risk_profile, total_cash):
    """
    Allocates cash into specific ETFs based on user risk tolerance.
    """
    allocation = {}
    
    if risk_profile == "Conservative (Preserve Capital)":
        # 70% Safe/Bonds, 20% Div Growth, 10% High Yield
        allocation = {"SGOV": 0.40, "BND": 0.30, "SCHD": 0.20, "JEPI": 0.10}
        
    elif risk_profile == "Moderate (Balance)":
        # 30% Safe/Bonds, 50% Div Growth, 20% High Yield
        allocation = {"USFR": 0.10, "BND": 0.20, "SCHD": 0.30, "VYM": 0.20, "JEPI": 0.20}
        
    elif risk_profile == "Income Focus (Max Cash Flow)":
        # 10% Safe, 40% Div Growth, 50% High Yield
        allocation = {"SGOV": 0.10, "SCHD": 0.20, "O": 0.20, "JEPI": 0.25, "JEPQ": 0.25}

    # Calculate exact dollar amounts and shares
    portfolio_data = []
    tickers = list(allocation.keys())
    prices = get_live_data(tickers)
    
    for ticker, weight in allocation.items():
        amount = total_cash * weight
        price = prices[ticker]
        shares = int(amount / price)
        
        db_info = ETF_DB[ticker]
        est_yearly_income = amount * db_info["Yield"]
        
        portfolio_data.append({
            "Ticker": ticker,
            "Name": db_info["Name"],
            "Type": db_info["Type"],
            "Weight": f"{weight*100:.0f}%",
            "Allocated ($)": amount,
            "Price ($)": price,
            "Shares": shares,
            "Est. Yield (%)": f"{db_info['Yield']*100:.1f}%",
            "Est. Annual Income ($)": est_yearly_income
        })
        
    return pd.DataFrame(portfolio_data)

# -----------------------------------------------------------------------------
# 4. UI LAYOUT
# -----------------------------------------------------------------------------

st.title("👴 Retiree Income Planner")
st.markdown("""
**Plan your retirement paycheck.** This tool helps you build a portfolio designed to generate regular cash flow while managing risk.
""")

st.divider()

# --- SIDEBAR INPUTS ---
with st.sidebar:
    st.header("1. Financial Details")
    total_savings = st.number_input("Total Capital to Invest ($)", value=500000, step=10000, help="The total amount of money you have ready to invest.")
    
    annual_need = st.number_input("Annual Cash Needed ($)", value=24000, step=1000, help="How much cash do you need this portfolio to pay you per year?")
    
    st.header("2. Risk Profile")
    risk_level = st.selectbox("Risk Tolerance", 
        ["Conservative (Preserve Capital)", "Moderate (Balance)", "Income Focus (Max Cash Flow)"],
        index=1
    )
    
    st.header("3. Withdrawal Plan")
    payout_freq = st.radio("I want to withdraw money:", ["Every 6 Months", "Every 12 Months"])
    
    btn_calc = st.button("Generate Income Plan", type="primary")

# --- MAIN LOGIC ---

if btn_calc:
    with st.spinner("Building your income portfolio..."):
        df = build_portfolio(risk_level, total_savings)
        
    # --- SUMMARY METRICS ---
    total_generated_income = df["Est. Annual Income ($)"].sum()
    portfolio_yield = (total_generated_income / total_savings) * 100
    required_yield = (annual_need / total_savings) * 100
    income_gap = total_generated_income - annual_need
    
    # COLUMNS FOR METRICS
    m1, m2, m3 = st.columns(3)
    m1.metric("Projected Portfolio Income", f"${total_generated_income:,.0f} / yr")
    m2.metric("Income You Need", f"${annual_need:,.0f} / yr")
    m3.metric("Your Portfolio Yield", f"{portfolio_yield:.2f}%")

    st.divider()
    
    # --- SUSTAINABILITY CHECK ---
    st.subheader("📊 Health Check")
    
    if income_gap >= 0:
        st.success(f"✅ **Safe Plan:** Your portfolio generates **${income_gap:,.0f}** more than you need! You can reinvest the surplus to fight inflation.")
        shortfall = False
    else:
        st.warning(f"⚠️ **Income Gap:** You need ${annual_need:,.0f}, but this portfolio only generates ${total_generated_income:,.0f}.")
        st.markdown(f"**Deficit:** ${abs(income_gap):,.0f} per year.")
        
        # Advice for deficit
        if required_yield > 8.0:
            st.error("🛑 **Danger:** You are trying to withdraw over 8% per year. This will deplete your savings quickly. Please lower your expected income or add more capital.")
        else:
            st.info("💡 **Solution:** You will need to sell a small portion of your principal (shares) each year to cover the difference. This is normal for many retirees.")
        shortfall = True

    # --- PORTFOLIO TABLE ---
    st.subheader("Your ETF Portfolio")
    
    # Formatting for display
    display_df = df.copy()
    display_df["Allocated ($)"] = display_df["Allocated ($)"].apply(lambda x: f"${x:,.0f}")
    display_df["Est. Annual Income ($)"] = display_df["Est. Annual Income ($)"].apply(lambda x: f"${x:,.0f}")
    display_df["Price ($)"] = display_df["Price ($)"].round(2)
    
    st.dataframe(display_df, use_container_width=True, hide_index=True)
    
    # --- VISUALIZATION (Replaces the broken image link) ---
    st.subheader("Asset Allocation")
    st.bar_chart(df.set_index("Ticker")["Allocated ($)"])

    # --- WITHDRAWAL SCHEDULE ---
    st.subheader("🗓️ Withdrawal Schedule")
    
    if payout_freq == "Every 6 Months":
        payout_amt = annual_need / 2
        st.info(f"**Plan:** Withdraw **${payout_amt:,.0f}** every 6 months.")
        st.markdown(f"""
        1. **June 1st:** Collect dividends. If total is less than ${payout_amt:,.0f}, sell shares of the asset that has grown the most.
        2. **Dec 1st:** Repeat.
        """)
    else:
        payout_amt = annual_need
        st.info(f"**Plan:** Withdraw **${payout_amt:,.0f}** once a year.")
        st.markdown(f"""
        1. **Dec 1st:** Review total dividends collected in your cash account.
        2. Sell shares if necessary to reach **${payout_amt:,.0f}**.
        """)

else:
    st.info("👈 Enter your retirement details in the sidebar and click **Generate Income Plan**.")