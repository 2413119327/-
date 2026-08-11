"""
小智助手 —— 图形界面入口 (Streamlit)
双击运行或执行 streamlit run app.py 即可在浏览器里和小智聊天。
"""

import streamlit as st
from agent import Agent

# 网页标题和图标
st.set_page_config(page_title="小智助手", page_icon="🤖")
st.title("🤖 小智助手 - 您的智能伙伴")

# 创建或复用小智的大脑（缓存起来，不会每次刷新都新建）
@st.cache_resource
def get_agent():
    return Agent()

agent = get_agent()

# 初始化聊天记录，保存在会话状态里
if "messages" not in st.session_state:
    st.session_state.messages = []

# 把历史消息显示出来
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# 当用户在输入框里打字并回车时
if prompt := st.chat_input("随便问我点什么吧……"):
    # 显示用户消息
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # 让小智生成回答
    with st.chat_message("assistant"):
        with st.spinner("小智正在思考……"):
            response = ""
            for chunk in agent.chat(prompt):
                response += chunk
            st.markdown(response)
    st.session_state.messages.append({"role": "assistant", "content": response})

# 侧边栏：放置一些控制按钮
with st.sidebar:
    st.header("⚙️ 控制面板")
    if st.button("🧹 清空记忆"):
        agent.reset_memory()
        st.session_state.messages = []
        st.success("记忆已清空，我们可以重新开始聊天啦！")
    st.caption(f"当前模型：{agent.model}")