# -*- coding: utf-8 -*-
"""
西游文字冒险 · 国风开始界面与存档界面
====================================
接入方式见文件末尾的「使用说明」。

功能：
1. 仿《蛊界永生》风格的开始页：书法标题、朱红印章、山水底纹、
   绿色“继续游戏”主按钮、米色“新的一世 / 读取存档”按钮。
2. 存档面板：自动存档 + 6 个手动存档槽，每槽显示道号、境界、地点、时间。
3. 支持导出 TXT、导入 TXT/JSON。
4. 存档文件保存在本文件所在目录：save_auto.json / save_1.json ... save_6.json。
"""

import os
import json
import html
from datetime import datetime

import streamlit as st

try:
    from xiyou_story_system import REALMS, MAPS
except Exception:
    # 单独预览时也不报错，使用最小兜底数据
    REALMS = [{"name": "凡胎"}, {"name": "开灵"}, {"name": "炼气"}, {"name": "筑基"},
              {"name": "金丹"}, {"name": "地仙"}, {"name": "天仙"}, {"name": "金仙"}]
    MAPS = {"huaguoshan": {"name": "花果山"}}

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
AUTO_SAVE = os.path.join(BASE_DIR, "save_auto.json")
MANUAL_SAVE_COUNT = 6

# 会被写入存档的字段。不要把 OpenAI client、Streamlit 内部对象放进来。
SAVE_KEYS = [
    "player_name", "game_mode",
    "realm_idx", "qi", "morality", "shichen", "game_day",
    "sign_days", "today_signed", "peach_buff",
    "materials", "peaches", "sign_points", "equip", "equip_bag",
    "forge_level", "craft_pity", "area_progress", "area_boss_cleared", "done_nodes",
    "current_map", "current_story_node", "unlocked_maps", "story_page",
    "current_scene", "free_chat_history", "openworld_history",
    "total_prompt", "total_completion", "qa_cache",
    "ai_chat_history", "ai_panel_open",
]

DEFAULT_STATE = {
    "player_name": "孙悟空",
    "game_mode": "猴王出世·养成剧情",
    "realm_idx": 0,
    "qi": 0,
    "morality": 0,
    "shichen": 0,
    "game_day": 1,
    "sign_days": 0,
    "today_signed": False,
    "peach_buff": None,
    "materials": {"兽骨": 0, "灵木": 0, "妖丹": 0, "精铁": 0, "灵石": 0},
    "peaches": {"普通蟠桃": 0, "千年蟠桃": 0, "万年蟠桃": 0},
    "sign_points": 0,
    "equip": {"武器": None, "护甲": None, "饰品": None},
    "equip_bag": [],
    "forge_level": 0,
    "craft_pity": {"good": 0, "epic": 0},
    "area_progress": {},
    "area_boss_cleared": [],
    "done_nodes": [],
    "current_map": "huaguoshan",
    "current_story_node": "hgs_chushi",
    "unlocked_maps": {"huaguoshan"},
    "story_page": "map",
    "current_scene": "scene_1",
    "free_chat_history": [],
    "openworld_history": [],
    "total_prompt": 0,
    "total_completion": 0,
    "qa_cache": {},
}


# ==========================================================
# 样式
# ==========================================================

START_CSS = """
<style>
/* 开始页整体纸张感 */
.start-wrap {
    max-width: 560px;
    margin: 0 auto;
    padding: 1.2rem 0.4rem 0;
}

.start-title-row {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0.5rem;
    margin: 1.6rem 0 0.4rem;
}

.start-game-title {
    font-family: "STKaiti", "KaiTi", "Kaiti SC", "FangSong", serif;
    font-size: clamp(3.4rem, 13vw, 5.4rem);
    font-weight: 900;
    color: #4a2d18;
    letter-spacing: 0.08em;
    line-height: 1.05;
    text-shadow: 0 2px 0 rgba(120, 80, 35, 0.12);
}

.start-seal {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 1.85rem;
    height: 1.85rem;
    background: #a63a2c;
    color: #fff8e8;
    border: 2px solid #8f2d22;
    border-radius: 0.35rem;
    font-family: "STKaiti", "KaiTi", serif;
    font-size: 1.35rem;
    font-weight: 900;
    transform: rotate(4deg);
    box-shadow: 0 2px 5px rgba(100, 30, 20, .25);
}

.start-slogan {
    text-align: center;
    color: #6b563c;
    font-family: "STKaiti", "KaiTi", serif;
    font-size: clamp(1.05rem, 4vw, 1.35rem);
    letter-spacing: 0.18em;
    margin: 0.6rem 0 1.4rem;
}

.start-divider {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0.6rem;
    margin: 0.8rem auto 1.6rem;
    color: #a9854c;
}
.start-divider .line {
    height: 1px;
    width: 38%;
    background: linear-gradient(90deg, transparent, #b99a62, transparent);
}
.start-divider .diamond {
    width: 0.55rem;
    height: 0.55rem;
    border: 1px solid #a9854c;
    transform: rotate(45deg);
}

/* 开始页按钮：绿色主按钮 + 米色次按钮 */
.start-wrap .stButton button,
.save-panel .stButton button {
    border-radius: 14px !important;
    font-family: "STKaiti", "KaiTi", "Kaiti SC", serif !important;
    font-weight: 800 !important;
    font-size: 1.22rem !important;
    padding: 0.72rem 1rem !important;
    white-space: pre-line !important;
    line-height: 1.45 !important;
    letter-spacing: 0.08em;
}

.start-wrap .stButton button[kind="primary"],
.save-panel .stButton button[kind="primary"] {
    background: linear-gradient(180deg, #2e6e58 0%, #1e4d3f 100%) !important;
    border: 2px solid #c8a45d !important;
    color: #fff8df !important;
    box-shadow: 0 6px 14px rgba(31, 77, 63, .25);
}

.start-wrap .stButton button[kind="secondary"],
.save-panel .stButton button[kind="secondary"] {
    background: linear-gradient(180deg, #fdf7e8 0%, #f1e4c8 100%) !important;
    border: 1.5px solid #b9975b !important;
    color: #3a2a18 !important;
    box-shadow: 0 3px 8px rgba(90, 60, 20, .08);
}

.start-wrap .stButton button:disabled {
    opacity: .55 !important;
}

.start-small-link {
    text-align: center;
    margin-top: 0.8rem;
    color: #2f6b58;
    font-weight: 700;
}

.start-version {
    text-align: center;
    color: #8a785e;
    font-size: .95rem;
    margin-top: .8rem;
    letter-spacing: .08em;
}

.start-disclaimer {
    text-align: center;
    color: #8a785e;
    font-size: .78rem;
    line-height: 1.7;
    margin-top: 1.2rem;
}

.start-mountains {
    width: 100%;
    margin-top: 1.2rem;
    opacity: .75;
}

/* 存档卡片 */
.save-panel [data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(255, 252, 244, .94) !important;
    border: 1.5px solid #d8c391 !important;
    border-radius: 18px !important;
    box-shadow: 0 5px 16px rgba(90, 60, 20, .09) !important;
}

.save-title {
    text-align: center;
    font-family: "STKaiti", "KaiTi", serif;
    font-size: 2rem;
    font-weight: 900;
    color: #3d2a18;
    margin: .2rem 0 1rem;
}

.save-section-title {
    font-family: "STKaiti", "KaiTi", serif;
    font-size: 1.25rem;
    font-weight: 900;
    color: #3d2a18;
    border-left: 4px solid #2e6e58;
    padding-left: .6rem;
    margin: .8rem 0 .6rem;
}

.save-card-head {
    display: flex;
    align-items: center;
    gap: .65rem;
    margin-bottom: .35rem;
}

.save-avatar {
    width: 46px;
    height: 46px;
    flex: 0 0 46px;
    border-radius: 50%;
    background: #e8d9b8;
    border: 1.5px solid #c7a35c;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.55rem;
}

.save-name {
    font-size: 1.15rem;
    font-weight: 900;
    color: #3a2a18;
    line-height: 1.2;
}

.realm-badge {
    display: inline-block;
    margin-top: .15rem;
    padding: .08rem .55rem;
    border-radius: 999px;
    background: #dff1ec;
    border: 1px solid #9fc9bd;
    color: #246b58;
    font-size: .86rem;
    font-weight: 700;
}

.save-meta {
    color: #76644c;
    font-size: .92rem;
    line-height: 1.6;
    margin: .35rem 0 .7rem;
}

.empty-save {
    color: #9a886d;
    text-align: center;
    padding: .8rem 0;
    font-family: "STKaiti", "KaiTi", serif;
    font-size: 1.05rem;
}
</style>
"""

MOUNTAIN_SVG = """
<svg class="start-mountains" viewBox="0 0 1200 260" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">
  <path d="M0,210 L110,150 L210,205 L330,120 L460,195 L590,145 L720,205 L850,135 L990,200 L1100,160 L1200,190 L1200,260 L0,260 Z" fill="#8fa094" opacity=".22"/>
  <path d="M0,235 L140,185 L260,225 L410,170 L560,225 L700,185 L850,230 L1000,180 L1140,220 L1200,205 L1200,260 L0,260 Z" fill="#6f8175" opacity=".20"/>
  <path d="M850,118 L858,104 L866,118 Z M866,118 L875,101 L884,118 Z" fill="#5d6f64" opacity=".35"/>
  <path d="M1030,150 L1038,136 L1046,150 Z M1046,150 L1055,133 L1064,150 Z" fill="#5d6f64" opacity=".28"/>
</svg>
"""


# ==========================================================
# 存档读写
# ==========================================================

def _save_path(slot):
    if slot == "auto":
        return AUTO_SAVE
    return os.path.join(BASE_DIR, f"save_{slot}.json")


def collect_state():
    """只收集可序列化的游戏字段。"""
    data = {}
    for key in SAVE_KEYS:
        if key in st.session_state:
            value = st.session_state[key]
            if isinstance(value, set):
                value = sorted(value)
            data[key] = value
    data["saved_at"] = datetime.now().strftime("%m月%d日 %H:%M")
    data["saved_iso"] = datetime.now().isoformat(timespec="seconds")
    data["version"] = "3.3.0-start-ui"
    return data


def save_game(slot="auto"):
    data = collect_state()
    with open(_save_path(slot), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return data


def load_game(slot="auto"):
    path = _save_path(slot)
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def list_manual_saves():
    result = []
    for i in range(1, MANUAL_SAVE_COUNT + 1):
        data = load_game(i)
        result.append((i, data))
    return result


def apply_save(data):
    """把存档写回 session_state。"""
    if not isinstance(data, dict):
        return False
    for key, value in data.items():
        if key in ("saved_at", "saved_iso", "version"):
            continue
        if key == "player_name":
            # player_name 是「道号」输入框的 widget key，本轮输入框已经创建，
            # 不能在创建之后直接赋值。先暂存，等下一轮渲染、输入框创建前写入。
            st.session_state["_pending_player_name"] = value
            continue
        if key == "unlocked_maps":
            value = set(value)
        if key in ("area_boss_cleared", "done_nodes"):
            value = set(value)
        if key == "area_progress":
            value = {str(k): int(v) for k, v in dict(value or {}).items()}
        if key == "equip_bag":
            value = list(value or [])
        st.session_state[key] = value
    st.session_state.setdefault("shichen", 0)
    if "shichen" not in data and "game_day" in data:
        # 旧存档只有天数，换算成时辰
        st.session_state["shichen"] = max(0, (int(data["game_day"]) - 1) * 12)
    st.session_state["game_day"] = int(st.session_state.get("shichen", 0)) // 12 + 1
    st.session_state["started"] = True
    st.session_state["show_save_panel"] = False
    if not st.session_state.get("story_page"):
        st.session_state["story_page"] = "map"
    return True


def _apply_pending_player_name():
    """在道号输入框创建之前，把读档保存的道号写进去。"""
    pending = st.session_state.pop("_pending_player_name", None)
    if pending is not None:
        st.session_state["player_name"] = pending


def auto_save(state=None):
    """游戏进行中自动保存。每轮交互结束时调用一次即可。"""
    try:
        save_game("auto")
    except Exception:
        # 自动存档失败不应阻断游戏
        pass


def reset_game_state():
    """新的一世：清空养成进度，保留道号。"""
    keep_name = st.session_state.get("player_name", "孙悟空")
    # player_name 由道号输入框持有，本轮已创建，不能 pop 后再赋值。
    for key in list(DEFAULT_STATE.keys()):
        if key == "player_name":
            continue
        st.session_state.pop(key, None)
    st.session_state.update(
        {k: v for k, v in DEFAULT_STATE.items() if k != "player_name"}
    )
    if "player_name" not in st.session_state:
        st.session_state["player_name"] = keep_name
    st.session_state["started"] = True
    st.session_state["show_save_panel"] = False
    st.session_state["story_page"] = "map"


def get_meta(data):
    if not data:
        return "孙悟空", "凡胎", "花果山", "无存档"
    name = data.get("player_name", "孙悟空")
    realm_idx = int(data.get("realm_idx", 0))
    realm = REALMS[min(realm_idx, len(REALMS) - 1)].get("name", "凡胎")
    map_id = data.get("current_map", "huaguoshan")
    location = MAPS.get(map_id, {}).get("name", "花果山")
    saved_at = data.get("saved_at", "未知时间")
    return name, realm, location, saved_at


# ==========================================================
# 开始界面
# ==========================================================

def _safe_html(text):
    return html.escape(str(text))


def render_start_screen():
    """
    渲染开始页。
    返回：continue / new / load / None
    调用方应在返回非 None 后自行 st.rerun() 或 st.stop()。
    """
    st.markdown(START_CSS, unsafe_allow_html=True)

    if st.session_state.get("show_save_panel"):
        render_save_panel()
        return "load"

    auto = load_game("auto")
    auto_name, auto_realm, auto_loc, auto_time = get_meta(auto)

    st.markdown('<div class="start-wrap">', unsafe_allow_html=True)

    st.markdown(f"""
    <div class="start-title-row">
        <span class="start-game-title">西游问道</span>
        <span class="start-seal">悟</span>
    </div>
    <div class="start-divider"><span class="line"></span><span class="diamond"></span><span class="line"></span></div>
    <div class="start-slogan">山高自有客行路，水深自有渡船人</div>
    """, unsafe_allow_html=True)

    # 读档写入的道号必须在输入框创建之前放进 session_state
    _apply_pending_player_name()

    st.text_input(
        "道号",
        key="player_name",
        max_chars=8,
        placeholder="请输入道号",
        label_visibility="collapsed",
    )

    if auto:
        continue_label = f"继续游戏\n{auto_name}·{auto_realm}"
        if st.button(continue_label, key="btn_continue", type="primary", use_container_width=True):
            apply_save(auto)
            st.rerun()
    else:
        st.button("继续游戏", disabled=True, use_container_width=True)

    if st.button("新的一世", key="btn_new", use_container_width=True):
        reset_game_state()
        st.rerun()

    if st.button("读取存档", key="btn_load", use_container_width=True):
        st.session_state["show_save_panel"] = True
        st.rerun()

    # 导出当前自动存档为 TXT
    if auto:
        txt = json.dumps(auto, ensure_ascii=False, indent=2)
        st.download_button(
            "导出原档 TXT ›",
            data=txt,
            file_name=f"xiyou_save_{auto_name}.txt",
            mime="text/plain",
            use_container_width=True,
        )
    else:
        st.markdown('<div class="start-small-link">暂无存档可导出</div>', unsafe_allow_html=True)

    if st.button("感谢名单", key="btn_thanks", use_container_width=True):
        st.info("感谢每一位试玩、提意见的朋友。西游之路，因为你们才走得更远。")

    st.markdown('<div class="start-version">测试版 3.3.0 · 花果山篇</div>', unsafe_allow_html=True)
    st.markdown(MOUNTAIN_SVG, unsafe_allow_html=True)
    st.markdown("""
    <div class="start-disclaimer">
        抵制不良游戏，拒绝盗版游戏。注意自我保护，谨防受骗上当。<br>
        适度游戏益脑，沉迷游戏伤身。合理安排时间，享受健康生活。
    </div>
    """, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)
    return None


# ==========================================================
# 存档面板
# ==========================================================

def _save_card_html(name, realm, location, saved_at, empty=False):
    if empty:
        return """
        <div class="save-card-head">
            <div class="save-avatar">🐒</div>
            <div class="save-name">空存档</div>
        </div>
        <div class="empty-save">尚未保存任何进度</div>
        """
    return f"""
    <div class="save-card-head">
        <div class="save-avatar">🐒</div>
        <div>
            <div class="save-name">{_safe_html(name)}</div>
            <span class="realm-badge">{_safe_html(realm)}</span>
        </div>
    </div>
    <div class="save-meta">
        {_safe_html(location)}<br>
        {_safe_html(saved_at)}
    </div>
    """


def render_save_panel():
    """
    渲染仿参考图的存档管理面板。
    在开始页和游戏内都可以调用。
    """
    st.markdown(START_CSS, unsafe_allow_html=True)
    st.markdown('<div class="save-panel">', unsafe_allow_html=True)

    st.markdown('<div class="save-title">读取存档</div>', unsafe_allow_html=True)

    # 自动存档
    auto = load_game("auto")
    auto_name, auto_realm, auto_loc, auto_time = get_meta(auto)
    with st.container(border=True):
        c1, c2 = st.columns([5, 1.4])
        with c1:
            st.markdown(_save_card_html(
                auto_name, auto_realm, auto_loc, auto_time, empty=not auto
            ), unsafe_allow_html=True)
        with c2:
            if auto:
                if st.button("读取", key="load_auto", use_container_width=True, type="primary"):
                    apply_save(auto)
                    st.rerun()
            else:
                st.button("读取", disabled=True, key="load_auto_disabled", use_container_width=True)
            if st.button("保存", key="save_auto", use_container_width=True):
                save_game("auto")
                st.success("已保存到自动存档")
                st.rerun()

    st.markdown('<div class="save-section-title">手动存档</div>', unsafe_allow_html=True)
    st.caption(f"{len([d for _, d in list_manual_saves() if d])} / {MANUAL_SAVE_COUNT}")

    slots = list_manual_saves()
    cols = st.columns(2)
    for idx, data in slots:
        col = cols[(idx - 1) % 2]
        with col:
            with st.container(border=True):
                st.caption(f"存档{['一','二','三','四','五','六'][idx-1]}")
                if data:
                    name, realm, location, saved_at = get_meta(data)
                    st.markdown(_save_card_html(name, realm, location, saved_at),
                                unsafe_allow_html=True)
                    b1, b2 = st.columns(2)
                    with b1:
                        if st.button("读取", key=f"load_{idx}", use_container_width=True, type="primary"):
                            apply_save(data)
                            st.rerun()
                    with b2:
                        if st.button("保存", key=f"save_{idx}", use_container_width=True):
                            save_game(idx)
                            st.success(f"已保存到存档{['一','二','三','四','五','六'][idx-1]}")
                            st.rerun()
                else:
                    st.markdown(_save_card_html("", "", "", "", empty=True),
                                unsafe_allow_html=True)
                    if st.button("保存到此", key=f"save_empty_{idx}", use_container_width=True):
                        save_game(idx)
                        st.success(f"已保存到存档{['一','二','三','四','五','六'][idx-1]}")
                        st.rerun()

    st.divider()

    # 导入 / 导出
    import_col, export_col = st.columns(2)
    with import_col:
        uploaded = st.file_uploader(
            "导入存档 TXT / JSON",
            type=["txt", "json"],
            key="import_save_file",
            label_visibility="collapsed",
        )
        if uploaded is not None:
            try:
                raw = uploaded.read().decode("utf-8")
                data = json.loads(raw)
                if st.button("确认导入", key="confirm_import", use_container_width=True):
                    apply_save(data)
                    st.success("存档导入成功")
                    st.rerun()
            except Exception:
                st.error("文件格式不正确，请选择本游戏导出的存档文件。")

    with export_col:
        current = collect_state()
        txt = json.dumps(current, ensure_ascii=False, indent=2)
        st.download_button(
            "导出当前存档 TXT",
            data=txt,
            file_name=f"xiyou_save_{st.session_state.get('player_name','孙悟空')}.txt",
            mime="text/plain",
            use_container_width=True,
        )

    if st.button("返回", key="save_panel_back", use_container_width=True):
        st.session_state["show_save_panel"] = False
        st.rerun()

    st.markdown('</div>', unsafe_allow_html=True)


# ==========================================================
# 使用说明（复制到 xiyou_web.py 顶部）
# ==========================================================
# 1. 把本文件和 xiyou_web.py 放在同一个文件夹。
# 2. xiyou_web.py 顶部导入：
#
#    from start_ui import (
#        render_start_screen, render_save_panel,
#        auto_save, reset_game_state,
#    )
#
# 3. 在所有 session_state 初始化完成后、模式选择 radio 之前加入：
#
#    if not st.session_state.get("started"):
#        render_start_screen()
#        st.stop()
#
# 4. 把原来的「📁 存档操作」整段替换为：
#
#    if st.button("📂 存档管理", use_container_width=True):
#        st.session_state["show_save_panel"] = True
#    if st.session_state.get("show_save_panel"):
#        render_save_panel()
#
# 5. 文件最后、Token 统计之前加入：
#
#    if st.session_state.get("started"):
#        auto_save()
#（注：内容由AI生成）
