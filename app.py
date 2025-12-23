import streamlit as st
import pandas as pd
import io

st.set_page_config(page_title="智慧排班系統", layout="wide")

# --- 核心函數區 ---

def load_data(file):
    """讀取上傳的 Excel/CSV 檔案，針對 TS線上預班本 格式優化"""
    try:
        if file.name.endswith('.csv'):
            try:
                # header=1 表示用第二行(日期)當標題
                df = pd.read_csv(file, header=1)
            except UnicodeDecodeError:
                df = pd.read_csv(file, header=1, encoding='big5')
        else:
            df = pd.read_excel(file, header=1)
        
        # 資料清理
        df = df.dropna(how='all', axis=0)
        
        # 尋找「姓名」欄位並重命名
        if '姓名' not in df.columns:
            cols = list(df.columns)
            if len(cols) > 1:
                df.rename(columns={cols[1]: '姓名'}, inplace=True)
        
        return df
        
    except Exception as e:
        st.error(f"檔案讀取發生錯誤: {e}")
        return None

def calculate_stats(df):
    """計算 OF 數量"""
    if df is None: return pd.DataFrame()
    
    calc_df = df.copy()
    
    def count_of(row):
        count = 0
        for val in row:
            if isinstance(val, str) and "OF" in val.upper():
                count += 1
        return count

    # 排除非日期的欄位
    exclude_cols = ['姓名', '備註']
    date_columns = [c for c in calc_df.columns if str(c) not in exclude_cols and 'Unnamed' not in str(c)]
    
    calc_df['OF總數'] = calc_df[date_columns].apply(count_of, axis=1)
    return calc_df[['姓名', 'OF總數']]

# --- 主程式區 ---

st.title("🏥 Python 智慧排班系統")

# 初始化 Session State
if 'main_df' not in st.session_state:
    st.session_state['main_df'] = None
if 'groups' not in st.session_state:
    st.session_state['groups'] = {}

# 側邊欄
with st.sidebar:
    st.header("功能選單")
    step = st.radio("步驟", ["1. 上傳與編輯檔案", "2. 人員分組", "3. 正式排班"])

# --- 步驟 1: 上傳與編輯 ---
if step == "1. 上傳與編輯檔案":
    st.subheader("📂 上傳並編輯排班表")
    uploaded_file = st.file_uploader("請上傳 Excel 或 CSV 檔案", type=['xlsx', 'csv'])
    
    # 邏輯：如果有上傳新檔案，且還沒讀入過，就讀取它
    if uploaded_file:
        # 使用 file_uploader 的 id 來判斷是否為新檔案，避免重複讀取覆蓋使用者的編輯
        if 'current_file_id' not in st.session_state or st.session_state['current_file_id'] != uploaded_file.file_id:
             df = load_data(uploaded_file)
             if df is not None:
                st.session_state['main_df'] = df
                st.session_state['current_file_id'] = uploaded_file.file_id
                st.rerun() # 重新整理以顯示數據

    # 顯示編輯器
    if st.session_state['main_df'] is not None:
        st.success("✅ 檔案已載入，您可以直接在下方表格修改內容：")
        st.caption("💡 提示：點擊儲存格即可編輯，修改後的內容會自動同步到後續步驟。")
        
        # 這裡將 st.dataframe 改為 st.data_editor
        # 並且將編輯後的結果直接存回 session_state
        edited_df = st.data_editor(
            st.session_state['main_df'], 
            num_rows="dynamic",  # 允許新增或刪除行
            use_container_width=True,
            key="step1_editor"
        )
        
        # 關鍵：將編輯後的結果即時更新回系統記憶體
        st.session_state['main_df'] = edited_df

# --- 步驟 2: 分組 ---
elif step == "2. 人員分組":
    st.subheader("👥 人員分組")
    if st.session_state['main_df'] is None:
        st.warning("⚠️ 請先回第一步上傳檔案")
    else:
        df = st.session_state['main_df']
        if '姓名' in df.columns:
            # 轉換為字串避免錯誤
            all_names = df['姓名'].dropna().astype(str).unique().tolist()
            
            col1, col2 = st.columns(2)
            with col1:
                st.info("🌞 白班組")
                # 過濾掉已經不存在於名單中的人(防止編輯後名字消失)
                valid_groups = {k:v for k,v in st.session_state['groups'].items() if k in all_names}
                
                current_day = [n for n in all_names if valid_groups.get(n) == '白班']
                day_shift = st.multiselect("選擇白班", all_names, default=current_day, key='day_sel')
            
            with col2:
                st.info("🌙 夜班組")
                rem = [n for n in all_names if n not in day_shift]
                current_night = [n for n in rem if valid_groups.get(n) == '夜班']
                if not current_day and not current_night: current_night = rem 
                night_shift = st.multiselect("選擇夜班", rem, default=current_night, key='night_sel')
                
            if st.button("💾 儲存分組"):
                groups = {n: '白班' for n in day_shift}
                groups.update({n: '夜班' for n in night_shift})
                st.session_state['groups'] = groups
                st.success("分組已儲存！")
        else:
            st.error("找不到「姓名」欄位，請在第一步編輯表格確認欄位名稱。")

# --- 步驟 3: 排班 ---
elif step == "3. 正式排班":
    st.subheader("📅 排班與統計")
    if st.session_state['main_df'] is None:
        st.warning("⚠️ 請先上傳檔案")
    else:
        df = st.session_state['main_df']
        groups = st.session_state['groups']
        
        view = st.radio("檢視模式", ["全部", "白班", "夜班"], horizontal=True)
        
        target_df = df.copy()
        if view != "全部":
            names = [n for n, g in groups.items() if g == view]
            if names:
                target_df = target_df[target_df['姓名'].isin(names)]
            else:
                st.info(f"目前沒有設定 {view} 的人員")

        # 編輯器 (Step 3 的編輯)
        st.markdown("### ✏️ 排班操作區")
        final_edited_df = st.data_editor(
            target_df, 
            num_rows="fixed", 
            use_container_width=True, 
            key="step3_editor"
        )
        
        # 統計
        st.markdown("### 📊 自動計算 OF")
        stats = calculate_stats(final_edited_df)
        
        col_res1, col_res2 = st.columns([1, 3])
        with col_res1:
            st.metric("顯示人數", f"{len(final_edited_df)} 人")
        with col_res2:
            if not stats.empty:
                st.dataframe(stats.T)
        
        # 下載
        csv = final_edited_df.to_csv(index=False).encode('utf-8-sig')
        st.download_button("📥 下載目前結果", csv, "排班結果.csv", "text/csv")
        