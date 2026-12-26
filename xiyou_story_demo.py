# -*- coding: utf-8 -*-
"""
剧情系统 · Streamlit 预览 Demo
运行：streamlit run xiyou_story_demo.py
用途：先把「据点 + 剧情 + 善恶值」跑通看效果，再合并进你的 xiyou_web.py
"""

import os
import streamlit as st
from dotenv import load_dotenv

from xiyou_story_system import (
    init_story_state, render_map_page, render_story_page,
    REALM_NAMES, karma_tier,
)

load_dotenv()

# ---------------- 玩家状态（真实项目里应存入 st.session_state 或存档文件）
if "player" not in st.session_state:
    st.session_state.player = init_story_state({
        "name": "孙悟空",
        "realm_index": 0,
        "qi": 0,
        "hp": 150,
        "mp": 80,
        "materials": {},
        "peaches": {"普通蟠桃": 1},
        "sign_value": 0,
        "game_day": 1,
    })

state = st.session_state.player

# ---------------- 顶部状态条
ri = min(state.get("realm_index", 0), 7)
tier, line = karma_tier(state.get("karma", 0))
c1, c2, c3 = st.columns([2, 2, 1])
c1.markdown(f"### {state.get('name','孙悟空')}")
c1.caption(f"境界：{REALM_NAMES[ri]}")
c2.metric("善恶值", state.get("karma", 0), tier)
c2.caption(line)
c3.metric("灵气", state.get("qi", 0))

st.divider()

# ---------------- 两个页签（正式版放到你原来的 6 个底部入口里）
tab_map, tab_story = st.tabs(["据点", "剧情"])
with tab_map:
    render_map_page(state)
with tab_story:
    render_story_page(
        state,
        api_key=os.getenv("OPENAI_API_KEY") or os.getenv("ARK_API_KEY"),
        base_url=os.getenv("OPENAI_BASE_URL") or os.getenv("ARK_BASE_URL"),
    )
#（注：内容由AI生成）
