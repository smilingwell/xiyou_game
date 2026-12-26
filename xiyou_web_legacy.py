# # xiyou_web.py
# # Version 1.0.0 西游文字冒险网页版
# import streamlit as st
# import os
# from openai import OpenAI
#
# # ---------------- 火山方舟客户端 ----------------
# client = OpenAI(
#     base_url="https://ark.cn-beijing.volces.com/api/v3",
#     api_key=os.getenv("ARK_API_KEY")
# )
#
# def get_story_reply(user_msg: str, system_prompt: str):
#     resp = client.chat.completions.create(
#         model="doubao-seed-evolving",
#         messages=[
#             {"role": "system", "content": system_prompt},
#             *st.session_state.history_raw,
#             {"role": "user", "content": user_msg}
#         ]
#     )
#     content = resp.choices[0].message.content
#     prompt_tokens = resp.usage.prompt_tokens
#     completion_tokens = resp.usage.completion_tokens
#     return content, prompt_tokens, completion_tokens
#
#
# # ---------------- 页面基础 & 样式 ----------------
# st.set_page_config(
#     page_title="西游文字冒险",
#     page_icon="🐒",
#     layout="centered"
# )
#
# st.markdown("""
# <style>
#     .stApp {
#         background-color: #fff8dd;
#     }
#     .stChatInput > div {
#         border-radius: 20px;
#     }
#     button {
#         border-radius: 20px !important;
#     }
# </style>
# """, unsafe_allow_html=True)
#
# st.title("🐒 西游文字冒险游戏")
# st.caption("Version 1.0.0｜大模型文字冒险 Demo")
#
# # 初始化会话存储
# if "history_raw" not in st.session_state:
#     st.session_state.history_raw = []
# if "total_prompt" not in st.session_state:
#     st.session_state.total_prompt = 0
# if "total_completion" not in st.session_state:
#     st.session_state.total_completion = 0
#
# # 模式选择
# mode = st.radio("选择游玩模式：", ["从头开始冒险", "直接进入经典名场面演示"])
#
# scene_dict = {
#     "五行山 救出孙悟空": "你是西游记冒险主持人，现在剧情是五行山，山下压着孙悟空，节奏快，适合demo，每次给玩家2～3个行动选项。",
#     "三打白骨精": "你是西游记冒险主持人，现在剧情是三打白骨精，节奏快，适合demo，每次给玩家2～3个行动选项。",
#     "火焰山借芭蕉扇": "你是西游记冒险主持人，现在剧情是过火焰山，节奏快，适合demo，每次给玩家2～3个行动选项。"
# }
# base_sys = "你是西游记文字冒险主持人，风格贴合原著，语言简短，每次给玩家2～3个行动选择。"
#
# if mode == "直接进入经典名场面演示":
#     selected_scene = st.selectbox("挑选名场面：", list(scene_dict.keys()))
#     sys_prompt = scene_dict[selected_scene]
# else:
#     sys_prompt = base_sys
#
# # 展示历史对话
# for item in st.session_state.history_raw:
#     with st.chat_message(item["role"]):
#         st.write(item["content"])
#
# user_input = st.chat_input("输入你的选择，例如：上前问话 / 绕道而行")
#
# if user_input:
#     story, pt, ct = get_story_reply(user_input, sys_prompt)
#     st.session_state.history_raw.append({"role": "user", "content": user_input})
#     st.session_state.history_raw.append({"role": "assistant", "content": story})
#     st.session_state.total_prompt += pt
#     st.session_state.total_completion += ct
#     st.rerun()
#
# # token统计面板
# st.info(f"输入Token：{st.session_state.total_prompt}｜输出Token：{st.session_state.total_completion}")
#
#
#
# if st.button("🔄 重置游戏"):
#     st.session_state.history_raw.clear()
#     st.session_state.total_prompt = 0
#     st.session_state.total_completion = 0
#     st.rerun()

# xiyou_web.py
# Version 1.2.0 西游文字冒险网页版｜多存档位
import streamlit as st
import os
import json
from openai import OpenAI

SAVE_SLOTS = ["save1.json", "save2.json", "save3.json"]

# ---------------- 火山方舟客户端 ----------------
client = OpenAI(
    base_url="https://ark.cn-beijing.volces.com/api/v3",
    api_key=os.getenv("ARK_API_KEY")
)

def get_story_reply(user_msg: str, system_prompt: str):
    resp = client.chat.completions.create(
        model="doubao-seed-evolving",
        messages=[
            {"role": "system", "content": system_prompt},
            *st.session_state.history_raw,
            {"role": "user", "content": user_msg}
        ]
    )
    content = resp.choices[0].message.content
    prompt_tokens = resp.usage.prompt_tokens
    completion_tokens = resp.usage.completion_tokens
    return content, prompt_tokens, completion_tokens

def save_slot(slot_idx: int):
    file = SAVE_SLOTS[slot_idx]
    data = {
        "history_raw": st.session_state.history_raw,
        "total_prompt": st.session_state.total_prompt,
        "total_completion": st.session_state.total_completion
    }
    with open(file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    st.success(f"✅ 存档 {slot_idx+1} 保存成功！")

def load_slot(slot_idx: int):
    file = SAVE_SLOTS[slot_idx]
    if os.path.exists(file):
        with open(file, "r", encoding="utf-8") as f:
            data = json.load(f)
        st.session_state.history_raw = data["history_raw"]
        st.session_state.total_prompt = data["total_prompt"]
        st.session_state.total_completion = data["total_completion"]
        st.success(f"✅ 读取存档 {slot_idx+1} 成功！")
        st.rerun()
    else:
        st.warning(f"⚠️ 存档 {slot_idx+1} 为空")

# ---------------- 页面基础 & 样式 ----------------
st.set_page_config(
    page_title="西游文字冒险",
    page_icon="🐒",
    layout="centered"
)

st.markdown("""
<style>
    .stApp {
        background-color: #fff8dd;
    }
    .stChatInput > div {
        border-radius: 20px;
    }
    button {
        border-radius: 20px !important;
    }
</style>
""", unsafe_allow_html=True)

st.title("🐒 西游文字冒险游戏")
st.caption("Version 1.2.0｜支持3个独立存档槽")

# 初始化会话存储
if "history_raw" not in st.session_state:
    st.session_state.history_raw = []
if "total_prompt" not in st.session_state:
    st.session_state.total_prompt = 0
if "total_completion" not in st.session_state:
    st.session_state.total_completion = 0

# 模式选择
mode = st.radio("选择游玩模式：", ["从头开始冒险", "直接进入经典名场面演示"])

scene_dict = {
    "五行山 救出孙悟空": "你是西游记冒险主持人，现在剧情是五行山，山下压着孙悟空，节奏快，适合demo，每次给玩家2～3个行动选项。",
    "三打白骨精": "你是西游记冒险主持人，现在剧情是三打白骨精，节奏快，适合demo，每次给玩家2～3个行动选项。",
    "火焰山借芭蕉扇": "你是西游记冒险主持人，现在剧情是过火焰山，节奏快，适合demo，每次给玩家2～3个行动选项。"
}
base_sys = "你是西游记文字冒险主持人，风格贴合原著，语言简短，每次给玩家2～3个行动选择。"

if mode == "直接进入经典名场面演示":
    selected_scene = st.selectbox("挑选名场面：", list(scene_dict.keys()))
    sys_prompt = scene_dict[selected_scene]
else:
    sys_prompt = base_sys

st.subheader("📁 存档操作")
# 三列：存档1、2、3
c1, c2, c3 = st.columns(3)
with c1:
    if st.button("💾存1"):
        save_slot(0)
    if st.button("📂读1"):
        load_slot(0)
with c2:
    if st.button("💾存2"):
        save_slot(1)
    if st.button("📂读2"):
        load_slot(1)
with c3:
    if st.button("💾存3"):
        save_slot(2)
    if st.button("📂读3"):
        load_slot(2)

if st.button("🔄 重置当前游戏"):
    st.session_state.history_raw.clear()
    st.session_state.total_prompt = 0
    st.session_state.total_completion = 0
    st.rerun()

# 展示历史对话
for item in st.session_state.history_raw:
    with st.chat_message(item["role"]):
        st.write(item["content"])

user_input = st.chat_input("输入你的选择，例如：上前问话 / 绕道而行")

if user_input:
    story, pt, ct = get_story_reply(user_input, sys_prompt)
    st.session_state.history_raw.append({"role": "user", "content": user_input})
    st.session_state.history_raw.append({"role": "assistant", "content": story})
    st.session_state.total_prompt += pt
    st.session_state.total_completion += ct
    st.rerun()

# token统计面板
st.info(f"输入Token：{st.session_state.total_prompt}｜输出Token：{st.session_state.total_completion}")