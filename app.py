"""
医学知识库助手 - Streamlit Web 界面
基于 RAG（检索增强生成）技术，对医学文献、临床指南、药品说明书等进行智能问答
"""

import os
import streamlit as st

from config import DATA_DIR, CHROMA_DIR, LLM_API_KEY
from rag_pipeline import (
    add_documents_to_db,
    create_qa_chain,
    ask_question,
)

# ============================================================
# 页面配置
# ============================================================
st.set_page_config(
    page_title="医学知识库助手",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================
# 侧边栏：文件上传 + 知识库管理
# ============================================================
with st.sidebar:
    st.title("🏥 医学知识库助手")
    st.markdown("---")

    # 文件上传区
    st.subheader("📄 上传医学文档")
    uploaded_files = st.file_uploader(
        "支持 PDF / TXT / MD 格式",
        type=["pdf", "txt", "md"],
        accept_multiple_files=True,
        help="上传医学文献、临床指南、药品说明书等文档",
    )

    if uploaded_files:
        if st.button("🚀 导入文档到知识库", type="primary"):
            with st.spinner("正在处理文档..."):
                saved_paths = []
                for f in uploaded_files:
                    os.makedirs(DATA_DIR, exist_ok=True)
                    save_path = os.path.join(DATA_DIR, f.name)
                    with open(save_path, "wb") as fp:
                        fp.write(f.getbuffer())
                    saved_paths.append(save_path)

                try:
                    add_documents_to_db(saved_paths)
                    st.success(f"✅ 成功导入 {len(uploaded_files)} 个医学文档！")
                    st.session_state["vectordb_ready"] = True
                except Exception as e:
                    st.error(f"❌ 导入失败：{str(e)}")

    st.markdown("---")

    # 知识库状态
    st.subheader("📊 医学知识库状态")
    chroma_dir = CHROMA_DIR
    if os.path.exists(chroma_dir) and os.listdir(chroma_dir):
        st.success("✅ 知识库已就绪")
        st.session_state["vectordb_ready"] = True
    else:
        st.info("📭 知识库为空，请上传医学文档")
        st.session_state["vectordb_ready"] = False

    if st.button("🗑️ 清空知识库", help="删除所有已导入的文档向量"):
        import shutil
        if os.path.exists(chroma_dir):
            shutil.rmtree(chroma_dir)
            st.session_state["vectordb_ready"] = False
            st.rerun()

    st.markdown("---")
    st.caption("💡 提示：上传医学文献、诊疗指南、药品说明书等，AI 将根据这些资料作答")


# ============================================================
# 主界面：聊天区
# ============================================================
st.title("🩺 医学知识问答")
st.caption("基于您上传的医学文档进行智能问答，回答均来自真实资料，不会凭空编造。")

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if "sources" in msg and msg["sources"]:
            with st.expander("📎 查看引用来源"):
                for i, doc in enumerate(msg["sources"], 1):
                    source = doc.metadata.get("source", "未知来源")
                    st.text(f"[来源 {i}] {source}")
                    st.text(doc.page_content[:200] + "...")

if prompt := st.chat_input("输入您的医学问题..."):
    # API Key 已内置在 .env 中，无需界面输入
    if not LLM_API_KEY:
        st.error("⚠️ 未配置 LLM_API_KEY，请在 .env 文件中设置")
        st.stop()

    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    if not st.session_state.get("vectordb_ready", False):
        st.warning("⚠️ 医学知识库为空，请先在侧边栏上传医学文档")
        st.stop()

    with st.chat_message("assistant"):
        with st.spinner("🩺 正在查阅医学资料..."):
            try:
                qa_chain = create_qa_chain()
                result = ask_question(qa_chain, prompt)

                answer = result["answer"]
                sources = result["source_documents"]

                st.markdown(answer)

                if sources:
                    with st.expander("📎 查看引用来源"):
                        for i, doc in enumerate(sources, 1):
                            source = doc.metadata.get("source", "未知来源")
                            st.text(f"[来源 {i}] {source}")
                            st.text(doc.page_content[:300] + "...")

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                    "sources": sources,
                })

            except Exception as e:
                error_msg = str(e)
                st.error(f"❌ 查询出错：{error_msg}")
                if "API key" in error_msg.lower() or "401" in error_msg:
                    st.info("💡 请检查 .env 文件中的 API Key 是否正确，以及账户是否有余额")

if not st.session_state.messages:
    st.info("👋 欢迎使用医学知识库助手！\n\n先在左侧侧边栏上传医学文献、临床指南或药品说明书，然后在这里提问。AI 将基于您上传的资料给出专业回答。")