import streamlit as st
import google.generativeai as genai
import PyPDF2
import json
import re

# --- 設定 ---
st.set_page_config(page_title="AIテストメーカー", layout="centered")
st.title("🎓 講義資料 de クイズ大会")

# --- サイドバー ---
with st.sidebar:
    st.header("設定")
    api_key = st.text_input("Gemini API Key", type="password")
    difficulty = st.selectbox("難易度", ["易しい", "普通", "難しい"])
    num_questions = st.slider("問題数", 1, 5, 3)

# --- 関数: PDFからテキスト抽出 ---
def extract_text_from_pdf(uploaded_file):
    reader = PyPDF2.PdfReader(uploaded_file)
    text = ""
    for page in reader.pages:
        text += page.extract_text()
    return text[:15000] # 文字数制限

# --- 関数: AIにクイズデータ生成を依頼 ---
def generate_quiz_data(text, api_key, difficulty, num):
    genai.configure(api_key=api_key)
    # ★ここであなたの環境で動いた「Gemini 2.0 Flash」を指定します
    model = genai.GenerativeModel('gemini-2.0-flash')

    prompt = f"""
    あなたは大学の教授です。以下の講義資料から、テストに出そうな{difficulty}4択クイズを{num}問作成してください。
    
    【重要】
    結果は必ず以下の**JSON形式のみ**で出力してください。余計な挨拶やMarkdown記号（```jsonなど）は不要です。
    
    [
      {{
        "question": "問題文",
        "options": ["選択肢A", "選択肢B", "選択肢C", "選択肢D"],
        "answer": "正解の選択肢（文字列そのもの）",
        "explanation": "解説文"
      }}
    ]

    【講義資料】
    {text}
    """
    
    try:
        response = model.generate_content(prompt)
        # 余計な文字が入っていた場合のクリーニング処理
        json_str = response.text.strip()
        if "```json" in json_str:
            json_str = re.search(r'```json(.*?)```', json_str, re.DOTALL).group(1)
        elif "```" in json_str:
            json_str = re.search(r'```(.*?)```', json_str, re.DOTALL).group(1)
            
        return json.loads(json_str)
    except Exception as e:
        st.error(f"AIのエラー: {e}")
        return []

# --- メイン画面 ---
uploaded_file = st.file_uploader("講義資料(PDF)をアップロード", type="pdf")

if uploaded_file and api_key:
    if "quiz_data" not in st.session_state:
        if st.button("クイズを作成開始！ 🎲", type="primary"):
            with st.spinner("AIが問題を生成中..."):
                text = extract_text_from_pdf(uploaded_file)
                st.session_state.quiz_data = generate_quiz_data(text, api_key, difficulty, num_questions)
                st.rerun()

    # クイズデータの表示
    if "quiz_data" in st.session_state and st.session_state.quiz_data:
        st.markdown("---")
        for i, q in enumerate(st.session_state.quiz_data):
            st.subheader(f"Q{i+1}. {q['question']}")
            
            # ラジオボタンで選択肢を表示
            user_answer = st.radio(f"Q{i+1}の回答を選択:", q['options'], key=f"radio_{i}")
            
            # 正解確認ボタン（各問題ごとに配置）
            if st.button(f"Q{i+1}の答え合わせ", key=f"btn_{i}"):
                if user_answer == q['answer']:
                    st.success(f"正解！ 🎉")
                else:
                    st.error(f"不正解... 正解は「{q['answer']}」です。")
                
                # 解説を表示
                st.info(f"💡 解説: {q['explanation']}")
            st.markdown("---")
        
        # リセットボタン
        if st.button("別の資料でやり直す"):
            del st.session_state.quiz_data
            st.rerun()